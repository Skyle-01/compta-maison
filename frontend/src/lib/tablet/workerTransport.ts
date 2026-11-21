import type { Transport } from "../api";

// The tablet has no server: requests go to a Web Worker that runs the Python backend
// (tablet/worker.mjs, copied to /tablet/ by `npm run build:tablet`).
const WORKER_URL = "/tablet/worker.mjs";

export const READ_ONLY_MESSAGE = "La tablette sert à consulter : les modifications se font sur le PC.";

type WorkerReply =
  | { id: number; status: number; headers: [string, string][]; body: Uint8Array }
  | { id: number; error: { code: string; message: string } }
  | { timings: Record<string, number> };

type Pending = { resolve: (reply: WorkerReply) => void; reject: (reason: unknown) => void };

let worker: Worker | null = null;
let nextId = 0;
const pending = new Map<number, Pending>();

function startWorker(): Worker {
  const w = new Worker(WORKER_URL, { type: "module" });
  w.onmessage = ({ data }: MessageEvent<WorkerReply>) => {
    if ("timings" in data) {
      console.info("[tablette] démarrage du backend (ms, cumulés)", data.timings);
      return;
    }
    pending.get(data.id)?.resolve(data);
    pending.delete(data.id);
  };
  // The script itself failed to load: every waiting request fails like an unreachable server.
  w.onerror = () => {
    for (const p of pending.values()) p.reject(new TypeError("Worker failed"));
    pending.clear();
    worker = null;
  };
  return w;
}

function ask(path: string): Promise<WorkerReply> {
  worker ??= startWorker();
  const id = nextId++;
  return new Promise((resolve, reject) => {
    pending.set(id, { resolve, reject });
    worker!.postMessage({ id, path });
  });
}

/** Read-only for now: every request but a GET gets the French refusal the pages print. */
export const workerTransport: Transport = async (path, init) => {
  if ((init?.method ?? "GET") !== "GET") {
    return Response.json({ detail: READ_ONLY_MESSAGE }, { status: 405 });
  }
  const reply = await ask(path);
  if ("error" in reply) {
    return Response.json({ detail: reply.error.message }, { status: reply.error.code === "no-database" ? 409 : 500 });
  }
  if (!("status" in reply)) throw new TypeError("Unexpected worker reply");
  return new Response(reply.status === 204 ? null : (reply.body as BodyInit), {
    status: reply.status,
    headers: reply.headers,
  });
};
