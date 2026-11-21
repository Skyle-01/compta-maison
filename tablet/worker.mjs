// Web Worker of the tablet app: runs the unchanged Python backend (Pyodide) and answers the
// requests of the page's transport (frontend/src/lib/tablet/workerTransport.ts).
//
// Messages in:  { id, path }                       one GET request
// Messages out: { id, status, headers, body }      its response
//               { id, error: { code, message } }   when the backend could not start
//               { timings }                        once, when the backend is up (milliseconds)

const base = new URL(".", import.meta.url).href;
const DATABASE_FILE = "compta.db";

class StartError extends Error {
  constructor(code, message) {
    super(message);
    this.code = code;
  }
}

async function fetchBytes(relativeUrl) {
  const res = await fetch(base + relativeUrl);
  if (!res.ok) throw new Error(`${relativeUrl}: HTTP ${res.status}`);
  return new Uint8Array(await res.arrayBuffer());
}

/** The database file kept in the origin-private file system, or null when none was loaded yet. */
async function readDatabase() {
  const root = await navigator.storage.getDirectory();
  try {
    const handle = await root.getFileHandle(DATABASE_FILE);
    return new Uint8Array(await (await handle.getFile()).arrayBuffer());
  } catch (e) {
    if (e.name === "NotFoundError") return null;
    throw e;
  }
}

async function startBackend() {
  const timings = {};
  const t0 = performance.now();
  const lap = (name) => (timings[name] = Math.round(performance.now() - t0));

  const database = await readDatabase();
  if (!database) {
    throw new StartError("no-database", "Aucune base de données n'est chargée sur cette tablette.");
  }

  const manifest = JSON.parse(new TextDecoder().decode(await fetchBytes("manifest.json")));
  const { loadPyodide } = await import(base + "pyodide/pyodide.mjs");
  const py = await loadPyodide({ indexURL: base + "pyodide/" });
  lap("pyodide");

  // loadPackage reports a package it could not fetch through errorCallback; make that fatal and
  // visible instead of failing later on an import.
  const loadErrors = [];
  await py.loadPackage(manifest.packages, { messageCallback: () => {}, errorCallback: (m) => loadErrors.push(m) });
  if (loadErrors.length) throw new Error("Packages not loaded: " + loadErrors.join(" | "));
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
  py.FS.writeFile("/data/" + DATABASE_FILE, database);
  py.runPython('import sys; sys.path[:0] = ["/tablet", "/backend"]');
  lap("files");

  const bridge = py.pyimport("bridge");
  await bridge.start("/data/" + DATABASE_FILE);
  lap("backend");
  postMessage({ timings });
  return bridge;
}

const backend = startBackend();
// An unhandled rejection of the start would only be logged: each request reports it itself.
backend.catch(() => {});

onmessage = async ({ data: { id, path } }) => {
  try {
    const bridge = await backend;
    const proxy = await bridge.get(path);
    const [status, headers, body] = proxy.toJs();
    proxy.destroy();
    postMessage({ id, status, headers, body });
  } catch (e) {
    const code = e instanceof StartError ? e.code : "failed";
    postMessage({ id, error: { code, message: e instanceof StartError ? e.message : String(e) } });
  }
};
