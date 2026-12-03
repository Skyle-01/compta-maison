// Prepares the files the tablet app serves next to the static export, in <outDir> (out/tablet):
// self-hosted Pyodide with only the packages the backend needs, python-multipart, the backend
// sources, the Worker and the bridge. Nothing is fetched at run time on the tablet.
// Usage: node tablet/build-assets.mjs <outDir>   (run by `npm run build:tablet --prefix frontend`)
import { createHash } from "node:crypto";
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, "..");
const outDir = process.argv[2];
if (!outDir) throw new Error("Usage: node tablet/build-assets.mjs <outDir>");

const pyodideDir = join(root, "frontend", "node_modules", "pyodide");
const pyodideVersion = JSON.parse(readFileSync(join(pyodideDir, "package.json"), "utf8")).version;
const cdn = `https://cdn.jsdelivr.net/pyodide/v${pyodideVersion}/full/`;
const cacheDir = join(here, "dist", "cache");
mkdirSync(cacheDir, { recursive: true });

// What `import app.main` needs from the Pyodide distribution (its dependencies are added below).
const WANTED = ["fastapi", "pydantic"];

function sha256(bytes) {
  return createHash("sha256").update(bytes).digest("hex");
}

/** Downloads a file once into the cache and checks its sha256. */
async function cached(name, url, expectedSha256) {
  const path = join(cacheDir, name);
  if (!existsSync(path)) {
    const res = await fetch(url);
    if (!res.ok) throw new Error(`${url}: HTTP ${res.status}`);
    writeFileSync(path, new Uint8Array(await res.arrayBuffer()));
  }
  const bytes = readFileSync(path);
  if (sha256(bytes) !== expectedSha256) throw new Error(`${name}: sha256 differs from ${expectedSha256}`);
  return bytes;
}

const lock = JSON.parse(readFileSync(join(pyodideDir, "pyodide-lock.json"), "utf8"));

// Closure of WANTED over the lock file's `depends`.
// The lock file keys use dashes (pydantic-core) while `depends` can use underscores.
const key = (name) => name.toLowerCase().replace(/[-_.]+/g, "-");
const needed = new Set();
const queue = [...WANTED];
while (queue.length) {
  const name = key(queue.pop());
  if (needed.has(name)) continue;
  if (!lock.packages[name]) throw new Error(`${name} is not in the Pyodide ${pyodideVersion} lock file`);
  needed.add(name);
  queue.push(...lock.packages[name].depends);
}

const pyodideOut = join(outDir, "pyodide");
mkdirSync(pyodideOut, { recursive: true });
for (const file of ["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip"]) {
  cpSync(join(pyodideDir, file), join(pyodideOut, file));
}
const trimmedLock = { info: lock.info, packages: {} };
for (const name of needed) {
  const pkg = lock.packages[name];
  trimmedLock.packages[name] = pkg;
  writeFileSync(join(pyodideOut, pkg.file_name), await cached(pkg.file_name, cdn + pkg.file_name, pkg.sha256));
}
writeFileSync(join(pyodideOut, "pyodide-lock.json"), JSON.stringify(trimmedLock));

// python-multipart is not in the distribution and FastAPI refuses to import the imports router
// without it: ship the pure-Python wheel at the version the backend pins.
const requirements = readFileSync(join(root, "backend", "requirements.txt"), "utf8");
const multipartVersion = /^python-multipart==(\S+)/m.exec(requirements)?.[1];
if (!multipartVersion) throw new Error("python-multipart is not pinned in backend/requirements.txt");
const pypi = await (await fetch(`https://pypi.org/pypi/python-multipart/${multipartVersion}/json`)).json();
const wheel = pypi.urls.find((u) => u.packagetype === "bdist_wheel" && u.filename.endsWith("py3-none-any.whl"));
if (!wheel) throw new Error(`no pure wheel of python-multipart ${multipartVersion} on PyPI`);
const wheelsOut = join(outDir, "wheels");
mkdirSync(wheelsOut, { recursive: true });
writeFileSync(join(wheelsOut, wheel.filename), await cached(wheel.filename, wheel.url, wheel.digests.sha256));

// The backend, unchanged: the Worker writes these files into Pyodide's file system.
const appOut = join(outDir, "app");
const appFiles = [];
function copyPython(dir) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const path = join(dir, entry.name);
    if (entry.isDirectory()) {
      if (entry.name !== "__pycache__") copyPython(path);
    } else if (entry.name.endsWith(".py")) {
      const rel = relative(join(root, "backend", "app"), path).replaceAll("\\", "/");
      mkdirSync(dirname(join(appOut, rel)), { recursive: true });
      cpSync(path, join(appOut, rel));
      appFiles.push(rel);
    }
  }
}
copyPython(join(root, "backend", "app"));

cpSync(join(here, "worker.mjs"), join(outDir, "worker.mjs"));
cpSync(join(here, "opfs-store.mjs"), join(outDir, "opfs-store.mjs"));
cpSync(join(here, "bridge.py"), join(outDir, "bridge.py"));
// What the tablet needs to install the app on its home screen (linked from the layout's metadata).
cpSync(join(here, "app.webmanifest"), join(outDir, "app.webmanifest"));
mkdirSync(join(outDir, "icons"), { recursive: true });
for (const icon of readdirSync(join(here, "icons")).filter((name) => name.endsWith(".png"))) {
  cpSync(join(here, "icons", icon), join(outDir, "icons", icon));
}
writeFileSync(
  join(outDir, "manifest.json"),
  JSON.stringify({
    pyodideVersion,
    packages: [...needed].sort(),
    wheels: [wheel.filename],
    appFiles: appFiles.sort(),
  }),
);
console.log(`tablet assets in ${outDir}: Pyodide ${pyodideVersion}, ${needed.size} packages, ${appFiles.length} backend files`);
