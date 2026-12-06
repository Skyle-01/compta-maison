// Web Worker of the tablet app: runs the unchanged Python backend (Pyodide), keeps the database
// file in OPFS and answers the page's transport (frontend/src/lib/tablet/workerTransport.ts).
//
// Messages in:  { id, kind: "request", method, path, body?, contentType? }   one request
//               { id, kind: "status" }                      is a database loaded?
//               { id, kind: "load-database", bytes }        check a file, then make it the database
// Messages out: { id, status, headers, body }               the response to a request
//               { id, hasDatabase, problem? }               the answer to a status (problem: the French
//                                                           reason why the stored database cannot be used)
//               { id, loaded: true }                        the database was loaded
//               { id, error: { code, message } }            the request failed (message in French)
//               { timings }                                 once, when the backend is up (milliseconds)

import { hasDatabase, readDatabase, saveDatabase } from "./opfs-store.mjs";

const base = new URL(".", import.meta.url).href;
const DATABASE_PATH = "/data/compta.db";
const CANDIDATE_PATH = "/data/candidate.db";
const SQLITE_HEADER = "SQLite format 3\0";

class RequestError extends Error {
  constructor(code, message) {
    super(message);
    this.code = code;
  }
}

// Right after a reload of the same address, Chromium sometimes cancels the downloads that are in
// flight about two seconds after the Worker starts (reproduced without this app: about 1 reload in
// 20; a whole burst of packages, or a single file). Tries made at once all fail too (seen: 3 tries of
// one file cancelled within the same millisecond), so every download of the Worker is tried again,
// up to 4 times, after a growing pause (0.25 s, 0.5 s, 1 s). The number of retries is reported with
// the start-up timings.
let retries = 0;
async function withRetries(task) {
  for (let attempt = 1; ; attempt++) {
    try {
      return await task();
    } catch (e) {
      if (attempt === 4) throw e;
      retries++;
      await new Promise((resolve) => setTimeout(resolve, 250 * 2 ** (attempt - 1)));
    }
  }
}

async function fetchBytes(relativeUrl) {
  return withRetries(async () => {
    const res = await fetch(base + relativeUrl);
    if (!res.ok) throw new Error(`${relativeUrl}: HTTP ${res.status}`);
    return new Uint8Array(await res.arrayBuffer());
  });
}

/** Pyodide with the backend's packages and sources: everything but the database. Started once, on first use. */
let runtime = null;
function getRuntime() {
  return (runtime ??= startRuntime());
}

async function startRuntime() {
  const timings = {};
  const t0 = performance.now();
  const lap = (name) => (timings[name] = Math.round(performance.now() - t0));

  const manifest = JSON.parse(new TextDecoder().decode(await fetchBytes("manifest.json")));
  const { loadPyodide } = await import(base + "pyodide/pyodide.mjs");
  const py = await withRetries(() => loadPyodide({ indexURL: base + "pyodide/" }));
  lap("pyodide");

  // loadPackage reports a package it could not fetch through errorCallback instead of throwing:
  // turn that into an error, so that it is retried and, if it stays, visible here and not later on
  // an import.
  await withRetries(async () => {
    const loadErrors = [];
    await py.loadPackage(manifest.packages, { messageCallback: () => {}, errorCallback: (m) => loadErrors.push(m) });
    if (loadErrors.length) throw new Error("Packages not loaded: " + loadErrors.join(" | "));
  });
  for (const wheel of manifest.wheels) py.unpackArchive(await fetchBytes("wheels/" + wheel), "wheel");
  lap("packages");

  for (const file of manifest.appFiles) {
    const target = "/backend/app/" + file;
    py.FS.mkdirTree(target.slice(0, target.lastIndexOf("/")));
    py.FS.writeFile(target, await fetchBytes("app/" + file));
  }
  py.FS.mkdirTree("/tablet");
  py.FS.writeFile("/tablet/bridge.py", await fetchBytes("bridge.py"));
  py.FS.mkdirTree("/data");
  py.runPython('import sys; sys.path[:0] = ["/tablet", "/backend"]');
  lap("files");

  return { py, bridge: py.pyimport("bridge"), timings, lap };
}

async function startBackend() {
  const database = await readDatabase();
  if (!database) {
    throw new RequestError("no-database", "Aucune base de données n'est chargée sur cette tablette.");
  }
  const { py, bridge, timings, lap } = await getRuntime();
  py.FS.writeFile(DATABASE_PATH, database);
  // The stored file was checked when it was loaded, but the app may have been updated since:
  // a database of another version is refused here too, never run under the new code.
  const problem = bridge.check_database(DATABASE_PATH);
  lap("check");
  if (problem) throw new RequestError("invalid-database", problem);
  await bridge.start(DATABASE_PATH);
  lap("backend");
  if (retries) timings.retries = retries;
  postMessage({ timings });
  return bridge;
}

/** Checks a file chosen by the owner and makes it the database. The page reloads afterwards. */
async function loadDatabase(bytes) {
  const header = new TextDecoder("latin1").decode(bytes.subarray(0, SQLITE_HEADER.length));
  if (header !== SQLITE_HEADER) {
    throw new RequestError(
      "invalid-database",
      "Ce fichier n'est pas une base SQLite. Choisissez le fichier compta.db copié depuis le PC.",
    );
  }
  const { py, bridge } = await getRuntime();
  py.FS.writeFile(CANDIDATE_PATH, bytes);
  try {
    const problem = bridge.check_database(CANDIDATE_PATH);
    if (problem) throw new RequestError("invalid-database", problem);
  } finally {
    py.FS.unlink(CANDIDATE_PATH);
  }
  await saveDatabase(bytes);
}

const backend = startBackend();
// An unhandled rejection of the start would only be logged: each request reports it itself.
backend.catch(() => {});

/** Is there a database the app can use? Waits for the start, which is what checks the stored file. */
async function databaseStatus() {
  if (!(await hasDatabase())) return { hasDatabase: false };
  try {
    await backend;
  } catch (e) {
    if (e instanceof RequestError && e.code === "invalid-database") return { hasDatabase: false, problem: e.message };
    // Any other failure of the start is not about the database: the pages report it.
  }
  return { hasDatabase: true };
}

// Requests and database loads run one at a time: a write and the save of the file that follows it
// must not overlap the next request, or a second write could land in the file between the read and
// the save, and a loaded database must not be replaced by the save of a write still in progress.
let queue = Promise.resolve();
function serialised(task) {
  const result = queue.then(task);
  queue = result.catch(() => {});
  return result;
}

/** One request to the backend. After a write that went through, the database file is stored in OPFS
 *  before the answer goes back, so an answer of success means the change survives a restart. */
async function answerRequest({ method, path, body, contentType }) {
  const bridge = await backend;
  const proxy = await bridge.request(method, path, body, contentType);
  const [status, headers, responseBody] = proxy.toJs();
  proxy.destroy();
  if (method !== "GET" && status < 400) {
    const { py } = await getRuntime();
    try {
      await saveDatabase(py.FS.readFile(DATABASE_PATH));
    } catch {
      // The change is in memory only: a reload brings back the last file that was stored.
      throw new RequestError(
        "not-saved",
        "La modification n'a pas pu être enregistrée sur la tablette. Rechargez la page : la dernière version enregistrée sera reprise.",
      );
    }
  }
  return { status, headers, body: responseBody };
}

onmessage = async ({ data }) => {
  const { id, kind } = data;
  try {
    if (kind === "status") {
      postMessage({ id, ...(await databaseStatus()) });
    } else if (kind === "load-database") {
      await serialised(() => loadDatabase(data.bytes));
      postMessage({ id, loaded: true });
    } else {
      postMessage({ id, ...(await serialised(() => answerRequest(data))) });
    }
  } catch (e) {
    const known = e instanceof RequestError;
    postMessage({ id, error: { code: known ? e.code : "failed", message: known ? e.message : String(e) } });
  }
};
