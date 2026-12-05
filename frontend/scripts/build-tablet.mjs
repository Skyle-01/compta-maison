// Builds the static export for the tablet (out/) and the files its in-browser backend needs
// (out/tablet/, see tablet/build-assets.mjs). A script, not an inline variable in package.json,
// because `VAR=x cmd` does not work in the Windows shell that npm uses.
import { spawnSync } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const frontend = join(dirname(fileURLToPath(import.meta.url)), "..");

function run(script, args, env = process.env) {
  const result = spawnSync(process.execPath, [script, ...args], { cwd: frontend, stdio: "inherit", env });
  if (result.status !== 0) process.exit(result.status ?? 1);
}

run(join(frontend, "node_modules", "next", "dist", "bin", "next"), ["build"], {
  ...process.env,
  NEXT_PUBLIC_COMPTA_TARGET: "tablet",
});
run(join(frontend, "..", "tablet", "build-assets.mjs"), ["out/tablet"]);
// Last file written into out/: the service worker lists every other file of the export.
run(join(frontend, "..", "tablet", "build-service-worker.mjs"), ["out"]);
// The export goes to the tablet: the build fails if it holds a database or a path of this PC.
run(join(frontend, "..", "tablet", "check-no-private-data.mjs"), ["out"]);
