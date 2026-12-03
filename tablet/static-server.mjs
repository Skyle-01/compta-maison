// Serves the tablet's static export (frontend/out) the way the app expects it: each file with its
// type, and a page address without extension (/budget) answered with its .html file. Shared by the
// desktop check (check-in-browser.mjs) and the server the iPad installs the app from (serve.mjs).
import { readFileSync } from "node:fs";
import { extname, join, normalize } from "node:path";

const TYPES = {
  ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css",
  ".png": "image/png", ".txt": "text/plain", ".ico": "image/x-icon", ".json": "application/json",
  ".wasm": "application/wasm", ".zip": "application/zip", ".whl": "application/octet-stream", ".py": "text/x-python",
  ".webmanifest": "application/manifest+json",
};

/** A request handler for `node:http` or `node:https`. `onEvent(text)` is told what went wrong
 *  (a 404, a response the client did not wait for). */
export function staticHandler(outDir, onEvent = () => {}) {
  return (req, res) => {
    res.on("close", () => {
      if (!res.writableFinished) onEvent(`aborted by the client: ${req.url}`);
    });
    let path;
    try {
      // `normalize` resolves any ".." before the join, so a request cannot leave outDir.
      path = normalize(decodeURIComponent(req.url.split("?")[0]));
    } catch {
      // A badly encoded address must not stop the server: it serves the tablet.
      res.writeHead(400);
      return res.end("bad request");
    }
    for (const candidate of [path, path + ".html", join(path, "index.html")]) {
      try {
        const body = readFileSync(join(outDir, candidate));
        res.writeHead(200, { "Content-Type": TYPES[extname(candidate)] ?? "application/octet-stream" });
        return res.end(body);
      } catch {
        // try the next candidate
      }
    }
    onEvent(`404 ${req.url}`);
    res.writeHead(404);
    res.end("not found");
  };
}
