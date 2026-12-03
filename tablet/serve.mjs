// Serves the tablet's static export (frontend/out) over HTTPS on the home network, so the iPad can
// open and install the app with nothing going over the internet. The certificates come from
// tablet/make-certificates.sh and live outside the repository.
// Usage: node tablet/serve.mjs <certificates folder> [--port 8443] [--offer <file>]
//   https://<this PC>:<port>/                   the app
//   http://<this PC>:<port + 1>/racine.crt      the root certificate, to install on the iPad once
//                                               (plain HTTP: the iPad does not trust the HTTPS yet)
//   https://<this PC>:<port>/fichier/<name>     with --offer: that one file as a download, to bring
//                                               a database to the iPad (encrypted on the way)
// Run `npm run build:tablet --prefix frontend` first. Ctrl+C stops both servers.
import { readFileSync } from "node:fs";
import { createServer as createHttpServer } from "node:http";
import { createServer as createHttpsServer } from "node:https";
import { basename, dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";
import { staticHandler } from "./static-server.mjs";

const { values, positionals } = parseArgs({
  options: { port: { type: "string", default: "8443" }, offer: { type: "string" } },
  allowPositionals: true,
});
const certificates = positionals[0];
if (!certificates) throw new Error("Usage: node tablet/serve.mjs <certificates folder> [--port 8443] [--offer <file>]");
const port = Number(values.port);
const outDir = join(dirname(fileURLToPath(import.meta.url)), "..", "frontend", "out");
const offered = values.offer ? "/fichier/" + encodeURIComponent(basename(values.offer)) : null;

const serveExport = staticHandler(outDir, (event) => console.log(event));
createHttpsServer(
  { key: readFileSync(join(certificates, "server.key")), cert: readFileSync(join(certificates, "server.crt")) },
  (req, res) => {
    if (offered && req.url === offered) {
      // Read at each request: the file may be replaced while the server runs.
      res.writeHead(200, { "Content-Type": "application/octet-stream", "Content-Disposition": "attachment" });
      return res.end(readFileSync(values.offer));
    }
    serveExport(req, res);
  },
).listen(port, "0.0.0.0");

const rootCertificate = readFileSync(join(certificates, "root.crt"));
createHttpServer((req, res) => {
  if (req.url !== "/racine.crt") {
    res.writeHead(404);
    return res.end("not found");
  }
  res.writeHead(200, { "Content-Type": "application/x-x509-ca-cert" });
  res.end(rootCertificate);
}).listen(port + 1, "0.0.0.0");

console.log(`app:              https://<this PC>:${port}/`);
console.log(`root certificate: http://<this PC>:${port + 1}/racine.crt`);
if (offered) console.log(`offered file:     https://<this PC>:${port}${offered}`);
