import type { Transport } from "../api";

// The tablet has no server: requests go to a Web Worker that runs the Python backend and keeps
// the database file (tablet/worker.mjs, copied to /tablet/ by `npm run build:tablet`).
const WORKER_URL = "/tablet/worker.mjs";

export const READ_ONLY_MESSAGE = "La tablette sert à consulter : les modifications se font sur le PC.";

type WorkerMessage =
  | { kind: "get"; path: string }
  | { kind: "status" }
  | { kind: "load-database"; bytes: Uint8Array };

type WorkerReply =
  | { id: number; status: number; headers: [string, string][]; body: Uint8Array }
  | { id: number; hasDatabase: boolean; problem?: string }
  | { id: number; loaded: true }
  | { id: number; error: { code: string; message: string } };

type Pending = { resolve: (reply: WorkerReply) => void; reject: (reason: unknown) => void };

/** What the diagnostics page shows about the Worker (there is no console to read on the tablet). */
export type WorkerDiagnostics = {
  /** Start-up steps in milliseconds since the Worker started, cumulated; null until the backend is up. */
  timings: Record<string, number> | null;
  /** Milliseconds between the opening of the page and the backend being up. */
  readyAfterMs: number | null;
  /** The last failure reported by the Worker, as it came. */
  lastError: string | null;
};

let worker: Worker | null = null;
let nextId = 0;
const pending = new Map<number, Pending>();
const diagnostics: WorkerDiagnostics = { timings: null, readyAfterMs: null, lastError: null };

export function workerDiagnostics(): WorkerDiagnostics {
  return { ...diagnostics };
}

function startWorker(): Worker {
  const w = new Worker(WORKER_URL, { type: "module" });
  w.onmessage = ({ data }: MessageEvent<WorkerReply | { timings: Record<string, number> }>) => {
    if ("timings" in data) {
      diagnostics.timings = data.timings;
      diagnostics.readyAfterMs = Math.round(performance.now());
      console.info("[tablette] démarrage du backend (ms, cumulés) " + JSON.stringify(data.timings));
      return;
    }
    if ("error" in data) diagnostics.lastError = data.error.message;
    pending.get(data.id)?.resolve(data);
    pending.delete(data.id);
  };
  // The script itself failed to load: every waiting request fails like an unreachable server.
  w.onerror = (event) => {
    diagnostics.lastError = event.message || "Le Worker n'a pas pu démarrer.";
    for (const p of pending.values()) p.reject(new TypeError("Worker failed"));
    pending.clear();
    worker = null;
  };
  return w;
}

function ask(message: WorkerMessage): Promise<WorkerReply> {
  worker ??= startWorker();
  const id = nextId++;
  return new Promise((resolve, reject) => {
    pending.set(id, { resolve, reject });
    worker!.postMessage({ id, ...message });
  });
}

export type DatabaseStatus = {
  loaded: boolean;
  /** Why the database stored on the tablet cannot be used (French), else null. */
  problem: string | null;
};

/** Is a usable database loaded on this tablet? Answers once the backend has started, since the
 *  start is what checks the stored file. Rejects when the worker cannot start. */
export async function databaseStatus(): Promise<DatabaseStatus> {
  const reply = await ask({ kind: "status" });
  if (!("hasDatabase" in reply)) throw new TypeError("Unexpected worker reply");
  return { loaded: reply.hasDatabase, problem: reply.problem ?? null };
}

/** Checks the chosen file and makes it the tablet's database; the error message is French. The
 *  running backend keeps the previous database until the page is reloaded. */
export async function loadDatabase(bytes: Uint8Array): Promise<void> {
  const reply = await ask({ kind: "load-database", bytes });
  if ("error" in reply) throw new Error(reply.error.message);
}

/** Read-only for now: every request but a GET gets the French refusal the pages print. */
export const workerTransport: Transport = async (path, init) => {
  if ((init?.method ?? "GET") !== "GET") {
    return Response.json({ detail: READ_ONLY_MESSAGE }, { status: 405 });
  }
  const reply = await ask({ kind: "get", path });
  if ("error" in reply) {
    // "failed" is an unexpected failure; the other codes say the tablet has no usable database.
    return Response.json({ detail: reply.error.message }, { status: reply.error.code === "failed" ? 500 : 409 });
  }
  if (!("status" in reply)) throw new TypeError("Unexpected worker reply");
  return new Response(reply.status === 204 ? null : (reply.body as BodyInit), {
    status: reply.status,
    headers: reply.headers,
  });
};
