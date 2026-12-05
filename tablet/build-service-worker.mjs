// Writes the offline service worker next to the static export: out/sw.js, from tablet/sw.js with
// the list of every file of the export and a version made from their content. Run after the export
// and the tablet assets are in place, and before the check for private data.
// Usage: node tablet/build-service-worker.mjs <outDir>   (run by `npm run build:tablet --prefix frontend`)
import { createHash } from "node:crypto";
import { readdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";

const outDir = process.argv[2];
if (!outDir) throw new Error("Usage: node tablet/build-service-worker.mjs <outDir>");

const SERVICE_WORKER = "sw.js";

/** Every file under `dir`, as an address path ("/budget.html"). */
function listFiles(dir, root = dir) {
  return readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const path = join(dir, entry.name);
    if (entry.isDirectory()) return listFiles(path, root);
    return "/" + relative(root, path).replaceAll("\\", "/");
  });
}

const files = listFiles(outDir)
  .filter((path) => path !== `/${SERVICE_WORKER}`)
  .sort();

// The worker looks files up by the path the browser sends, which is percent-encoded: a name the
// browser would write differently could never be found offline.
for (const path of files) {
  if (new URL(path, "http://app").pathname !== path) throw new Error(`${path}: not the address the browser would ask for`);
}

const hash = createHash("sha256");
for (const path of files) hash.update(`${path}\0${createHash("sha256").update(readFileSync(join(outDir, path))).digest("hex")}\n`);
const version = hash.digest("hex").slice(0, 12);

const template = readFileSync(join(dirname(fileURLToPath(import.meta.url)), SERVICE_WORKER), "utf8");
writeFileSync(join(outDir, SERVICE_WORKER), template.replace("__VERSION__", () => version).replace("__FILES__", () => JSON.stringify(files)));
console.log(`service worker ${version} in ${outDir}/${SERVICE_WORKER}: ${files.length} files`);
