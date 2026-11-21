// Builds the static export for the tablet (out/). A script, not an inline variable in package.json,
// because `VAR=x cmd` does not work in the Windows shell that npm uses.
import { spawnSync } from "node:child_process";

const result = spawnSync("npx", ["next", "build"], {
  stdio: "inherit",
  shell: true,
  env: { ...process.env, COMPTA_TARGET: "tablet" },
});
process.exit(result.status ?? 1);
