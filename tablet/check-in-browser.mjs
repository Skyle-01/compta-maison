// Checks the tablet static export in headless Edge, with no backend process: the database is
// loaded through the app's own screen, every page opens with data served by the Python backend
// running in the Worker, and the database survives a forced close of the browser.
// Usage: node tablet/check-in-browser.mjs <demo.db> [--keep-going]
//   Run `npm run build:tablet --prefix frontend` first. <demo.db> is the fictional demo database
//   (see "Throwaway demo DB" in .claude/CLAUDE.md), never the real one: it is stored in the
//   browser's origin-private file system. Edge path: $COMPTA_EDGE, else the Windows default.
//   Needs ports 3100 (static server) and 9333 and 9334 (Edge debugging) free.
// Set COMPTA_VERBOSE=1 to print the timeline and the Worker start-up timings (with "retries" when a
// package download had to be retried) on a success too.
// Exit code 0 when every check passed. On a failure the page text, the failed requests of the
// Worker and the server's aborted requests are printed.
import { spawn, spawnSync } from "node:child_process";
import { createServer } from "node:http";
import { mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { DatabaseSync } from "node:sqlite";
import { DATABASE_PREFIX, POINTER_FILE } from "./opfs-store.mjs";
import { staticHandler } from "./static-server.mjs";

const demoDb = process.argv[2];
if (!demoDb) throw new Error("Usage: node tablet/check-in-browser.mjs <demo.db>");
const scriptPath = fileURLToPath(import.meta.url);
const outDir = join(dirname(scriptPath), "..", "frontend", "out");
const EDGE = process.env.COMPTA_EDGE ?? "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe";
const WEB_PORT = 3100;
const PAGES = ["/", "/budget", "/statistiques", "/transactions", "/a-classer", "/categories", "/regles", "/import", "/export", "/settings", "/aide"];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// What went wrong on the way, printed only when a check fails.
const serverEvents = [];
const workerFailures = [];
const startups = [];
let navigations = 0;
// Timeline of navigations and Workers, to see what happens around a failed fetch.
const timeline = [];
const t0 = performance.now();
const stamp = (text) => timeline.push(`${String(Math.round(performance.now() - t0)).padStart(6)} ms  ${text}`);

// Static server: the export as the PC serves it to the tablet.
const server = createServer(staticHandler(outDir, (event) => serverEvents.push(event)));
server.on("clientError", (err) => serverEvents.push(`client error: ${err.code}`));
server.listen(WEB_PORT, "127.0.0.1");

// Files the app must refuse: not a SQLite file at all, and a SQLite file with another schema.
const scratch = mkdtempSync(join(tmpdir(), "compta-tablet-check-"));
const notSqlite = scriptPath;
const wrongSchema = join(scratch, "wrong-schema.db");
const wrong = new DatabaseSync(wrongSchema);
wrong.exec("CREATE TABLE unrelated (x INTEGER)");
wrong.close();

const profile = join(scratch, "edge-profile");
let nextId = 1;
const waiting = new Map();
const workerRequests = new Map(); // `${sessionId}:${requestId}` -> url
let edge;
let ws;

const send = (method, params = {}, sessionId) =>
  new Promise((resolve) => {
    const id = nextId++;
    waiting.set(id, resolve);
    ws.send(JSON.stringify({ id, method, params, ...(sessionId ? { sessionId } : {}) }));
  });

/** Starts Edge on the (persistent) profile and connects to its page. */
async function launch(debugPort) {
  edge = spawn(EDGE, ["--headless=new", `--remote-debugging-port=${debugPort}`, `--user-data-dir=${profile}`, "--no-first-run", "about:blank"], { stdio: "ignore" });
  let targets;
  for (let i = 0; i < 50 && !targets; i++) {
    try {
      targets = await (await fetch(`http://127.0.0.1:${debugPort}/json/list`)).json();
    } catch {
      await sleep(300);
    }
  }
  const page = targets.find((t) => t.type === "page");
  ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((r) => (ws.onopen = r));
  ws.onmessage = ({ data }) => {
    const m = JSON.parse(data);
    if (m.id && waiting.has(m.id)) {
      waiting.get(m.id)(m);
      waiting.delete(m.id);
    } else if (m.method === "Runtime.consoleAPICalled" && !m.sessionId && String(m.params.args[0]?.value).startsWith("[tablette]")) {
      startups.push(m.params.args[0].value);
    } else if (m.method === "Page.frameNavigated" && !m.params.frame.parentId) {
      navigations++;
      stamp(`page navigated to ${m.params.frame.url}`);
    } else if (m.method === "Target.detachedFromTarget") {
      stamp(`target detached ${m.params.sessionId}`);
    } else if (m.method === "Target.attachedToTarget" && m.params.targetInfo.type === "worker") {
      stamp(`worker attached ${m.params.targetInfo.url}`);
      // Watch the Worker's own network: Pyodide fetches its packages from there.
      send("Network.enable", {}, m.params.sessionId);
      send("Runtime.enable", {}, m.params.sessionId);
      send("Log.enable", {}, m.params.sessionId);
    } else if (m.method === "Log.entryAdded" && m.sessionId) {
      stamp(`browser log (${m.params.entry.level}): ${m.params.entry.text.slice(0, 200)} ${m.params.entry.url ?? ""}`);
    } else if (m.method === "Network.requestWillBeSent") {
      workerRequests.set(`${m.sessionId}:${m.params.requestId}`, m.params.request.url);
    } else if (m.method === "Network.loadingFailed") {
      const url = workerRequests.get(`${m.sessionId}:${m.params.requestId}`) ?? m.params.requestId;
      workerFailures.push(`${m.params.errorText} (canceled by the client: ${m.params.canceled}) ${url}`);
      stamp(`worker fetch failed: ${m.params.errorText} ${url.split("/").pop()}`);
    } else if (m.method === "Runtime.exceptionThrown" && m.sessionId) {
      workerFailures.push("worker exception: " + (m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text).slice(0, 300));
    }
  };
  await send("Target.setAutoAttach", { autoAttach: true, waitForDebuggerOnStart: false, flatten: true });
  await send("Runtime.enable");
  await send("Page.enable");
  await send("DOM.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: 1194, height: 834, deviceScaleFactor: 1, mobile: false });
}

function killEdge() {
  if (process.platform === "win32") spawnSync("taskkill", ["/pid", String(edge.pid), "/T", "/F"], { stdio: "ignore" });
  else edge.kill();
}

const evaluate = async (expression, awaitPromise = false) => {
  const r = await send("Runtime.evaluate", { expression, awaitPromise, returnByValue: true });
  if (r.result.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails).slice(0, 400));
  return r.result.result.value;
};
async function waitFor(expression, timeoutMs) {
  const start = performance.now();
  while (performance.now() - start < timeoutMs) {
    try {
      if (await evaluate(`!!(${expression})`)) return Math.round(performance.now() - start);
    } catch {
      // the page is still navigating
    }
    await sleep(250);
  }
  return null;
}
async function waitUntil(condition, timeoutMs) {
  const start = performance.now();
  while (performance.now() - start < timeoutMs) {
    if (condition()) return Math.round(performance.now() - start);
    await sleep(250);
  }
  return null;
}
async function open(path) {
  await send("Page.navigate", { url: `http://localhost:${WEB_PORT}${path}` });
  await waitFor("document.readyState === 'complete'", 15000);
}
/** Picks a file in the page's file input, as the owner does. */
async function pickFile(path) {
  const { result: doc } = await send("DOM.getDocument");
  const { result: input } = await send("DOM.querySelector", { nodeId: doc.root.nodeId, selector: "input[type=file]" });
  await send("DOM.setFileInputFiles", { files: [path], nodeId: input.nodeId });
}

const results = [];
const check = (name, ok, detail) => results.push({ name, ok, detail });
const allPassed = () => results.every((r) => r.ok);
const LOADING_SCREEN = "document.body.innerText.includes('Charger la base de données')";
const DASHBOARD_SHOWN = `document.querySelector('h1') && !${LOADING_SCREEN} && !document.body.innerText.includes('Chargement')`;

await launch(9333);

// A. No database yet: the app asks for one, and refuses a wrong file in French without storing it.
await open("/");
check("no database: the loading screen is shown", (await waitFor(LOADING_SCREEN, 60000)) !== null);
await pickFile(notSqlite);
check("a file that is not SQLite is refused", (await waitFor("document.body.innerText.includes('n\\'est pas une base SQLite')", 60000)) !== null);
await pickFile(wrongSchema);
check("a SQLite file of another schema is refused", (await waitFor("document.body.innerText.includes('ne correspond pas à la version')", 60000)) !== null);
check("the refused files were not stored: the loading screen stays", (await evaluate(LOADING_SCREEN)) === true);
await open("/diagnostic");
check("no database: the diagnostics page opens and says so", (await waitFor("document.body.innerText.includes('Chargée : non')", 60000)) !== null);
await open("/");
await waitFor(LOADING_SCREEN, 60000);

// B. The demo database is accepted and the app reloads on it.
await pickFile(demoDb);
check("the demo database is accepted and the dashboard opens", (await waitFor(DASHBOARD_SHOWN, 90000)) !== null);

// C. Every page opens with data. Each page load restarts the Worker.
const BAD_TEXT = ["Serveur injoignable", "Aucune base de données", "Erreur 5", "Erreur 4", "Failed", "Error:"];
for (const path of PAGES) {
  const start = performance.now();
  await open(path);
  const shown = await waitFor(DASHBOARD_SHOWN, 90000);
  await sleep(1500);
  const text = await evaluate("document.body.innerText");
  const bad = BAD_TEXT.filter((s) => text.includes(s));
  const ok = shown !== null && bad.length === 0;
  check(`page ${path}`, ok, `${Math.round(performance.now() - start)} ms`);
  if (!ok) {
    console.log(`page text of ${path}: ` + text.replace(/\s+/g, " ").slice(0, 700));
    if (!process.argv.includes("--keep-going")) break;
  }
}

if (allPassed()) {
  await open("/diagnostic");
  const DIAGNOSTICS = ["Chargée : oui", "Backend prêt", "Prêt après l'ouverture de la page", DATABASE_PREFIX];
  const shown = await waitFor(`${JSON.stringify(DIAGNOSTICS)}.every((s) => document.body.innerText.includes(s))`, 90000);
  check("the diagnostics page shows the start-up timings and the stored database", shown !== null);
  if (shown === null) console.log("diagnostics page: " + (await evaluate("document.body.innerText")).slice(0, 1500));
}

// D. Replacing the database from Réglages (the confirmation is accepted), then the app still works.
if (allPassed()) {
  await open("/settings");
  await waitFor("document.querySelector('input[type=file]')", 60000);
  await evaluate("window.confirm = () => true");
  // The page reloads once the new file is stored: that navigation is the proof it was saved.
  const before = navigations;
  await pickFile(demoDb);
  const reloaded = await waitUntil(() => navigations > before, 90000);
  check("the database is replaced from Réglages (the page reloads)", reloaded !== null);
  await open("/");
  check("the app works on the replaced database", (await waitFor(DASHBOARD_SHOWN, 90000)) !== null);
}

// E. A forced close of the browser (no clean shutdown) loses nothing: same profile, new process.
if (allPassed()) {
  killEdge();
  ws.close();
  await sleep(1500);
  await launch(9334);
  await open("/");
  check("the database survives a forced close of the browser", (await waitFor(DASHBOARD_SHOWN, 90000)) !== null);
}

// F. The app was updated after the database was loaded: a stored file of another version is
// refused at start, with the screen that loads a new one. The file is planted straight into the
// browser's storage, since the app's own screen would refuse it.
if (allPassed()) {
  const stale = readFileSync(wrongSchema).toString("base64");
  const name = `${DATABASE_PREFIX}1000000000000.db`;
  await evaluate(
    `(async () => {
      const dir = await navigator.storage.getDirectory();
      const write = async (name, bytes) => {
        const writable = await (await dir.getFileHandle(name, { create: true })).createWritable();
        await writable.write(bytes);
        await writable.close();
      };
      await write(${JSON.stringify(name)}, Uint8Array.from(atob("${stale}"), (c) => c.charCodeAt(0)));
      await write(${JSON.stringify(POINTER_FILE)}, new TextEncoder().encode(${JSON.stringify(name)}));
    })()`,
    true,
  );
  await open("/");
  const refused = await waitFor(`${LOADING_SCREEN} && document.body.innerText.includes('ne peut pas être utilisée')`, 90000);
  check("a stored database of another version is refused at start", refused !== null);
}

const failed = results.filter((r) => !r.ok);
for (const line of startups) console.log(line);
for (const r of results) console.log(`${r.ok ? "PASS" : "FAIL"}  ${r.name}  ${r.detail ?? ""}`);
if (failed.length || process.env.COMPTA_VERBOSE) {
  console.log("timeline:\n  " + timeline.join("\n  "));
  console.log("worker failures:", workerFailures.length ? "\n  " + workerFailures.join("\n  ") : "none");
  const notable = serverEvents.filter((e) => !e.includes("__next") && !e.includes("_rsc"));
  console.log("server events:", notable.length ? "\n  " + notable.join("\n  ") : "none");
}

killEdge();
ws.close();
server.close();
process.exit(failed.length ? 1 : 0);
