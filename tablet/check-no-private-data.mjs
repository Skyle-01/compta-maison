// Fails when the tablet's static export holds something private: a database, a statement or
// configuration file, or a path of this PC (the home folder, the repository, the data folder).
// The export is served to the tablet and may be copied elsewhere, so it must hold the app only.
// Usage: node tablet/check-no-private-data.mjs <outDir>   (run at the end of `npm run build:tablet`)
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, extname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";

const outDir = process.argv[2];
if (!outDir) throw new Error("Usage: node tablet/check-no-private-data.mjs <outDir>");

// The data folder holds a database, bank statements (CSV) and configuration (CSV, TOML): none of
// these file types belongs in the export.
const FORBIDDEN_EXTENSIONS = [".db", ".sqlite", ".sqlite3", ".csv", ".toml"];
const SQLITE_HEADER = "SQLite format 3";

/** The data folder as the backend finds it (`data_dir_from` in backend/app/db.py): the variable, else the per-user pointer file. */
function dataFolder() {
  if (process.env.COMPTA_DATA_DIR) return process.env.COMPTA_DATA_DIR;
  const base = process.env.APPDATA ?? join(homedir(), ".config");
  const pointer = join(base, "compta-maison", "data_dir.txt");
  return existsSync(pointer) ? readFileSync(pointer, "utf8").trim() : "";
}

// Paths are compared with one kind of separator and in lower case: a bundler may write them with
// "/", "\" or an escaped "\\".
const normalise = (text) => text.replace(/\\+/g, "/").toLowerCase();
const repository = join(dirname(fileURLToPath(import.meta.url)), "..");
const privatePaths = [
  ["the home folder", homedir()],
  ["the repository folder", repository],
  ["the data folder", dataFolder()],
]
  .filter(([, path]) => path)
  .map(([what, path]) => [what, normalise(path)]);

const problems = [];
function walk(dir) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const path = join(dir, entry.name);
    if (entry.isDirectory()) {
      walk(path);
      continue;
    }
    const name = relative(outDir, path);
    if (FORBIDDEN_EXTENSIONS.includes(extname(entry.name).toLowerCase())) problems.push(`${name}: file type not allowed in the export`);
    // latin1 keeps every byte, so a path is found in a binary file too.
    const content = readFileSync(path, "latin1");
    if (content.startsWith(SQLITE_HEADER)) problems.push(`${name}: a SQLite database`);
    const normalised = normalise(content);
    for (const [what, needle] of privatePaths) {
      if (normalised.includes(needle)) problems.push(`${name}: holds the path of ${what}`);
    }
  }
}
walk(outDir);

if (problems.length) {
  console.error(`private data in ${outDir}:\n  ` + problems.join("\n  "));
  process.exit(1);
}
console.log(`no private data in ${outDir} (file types, databases, ${privatePaths.length} paths of this PC)`);
