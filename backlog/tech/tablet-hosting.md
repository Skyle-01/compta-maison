# Tablet: serve the static app over HTTPS from the PC

## Context

A home-screen web app is installed from a web address. The tablet build (`npm run build:tablet --prefix frontend`) writes `frontend/out/`: the pages, plus `out/tablet/` (about 16 MB: Pyodide 314.0.8 trimmed to 13 packages, python-multipart, the unchanged `backend/app`, the Worker). It holds no private data: no database, no `inputs/`, no `config/` of the data folder (the guide screenshots are demo data). No Apple service may be involved (owner). Umbrella: `backlog/feat/tablet-port.md`.

Decision (owner, 2026-12-03): no third-party host and nothing over the internet. The PC serves `frontend/out` on the home network. Cloudflare Pages, GitHub Pages (public repositories only on the free plan) and a Cloudflare tunnel were looked at the same day and set aside for that reason.

Why it has to be HTTPS even at home: the storage API the database uses (`navigator.storage.getDirectory`) and service workers only exist in a secure context ([MDN](https://developer.mozilla.org/en-US/docs/Web/API/StorageManager/getDirectory), the [File System standard](https://fs.spec.whatwg.org/) marks it `[SecureContext]`), so a page served as `http://192.168...` cannot even load a database. A file opened from the Files app is not an option either, and a server running on the iPad itself would be an App Store app.

So the PC needs a certificate the iPad trusts, made without any third party:

- A private root certificate and a server certificate made on the PC with `openssl` (it comes with Git for Windows). Both stay outside the repository, with their keys.
- The root certificate is installed on the iPad as a profile and then switched on in Settings > General > About > Certificate Trust Settings ([Apple](https://support.apple.com/en-us/102390)): a device setting, no Apple account and no Apple service. Not tried on iPadOS 27.
- Apple's rules for a server certificate ([Apple](https://support.apple.com/en-us/103769)): 825 days at most, the server name in the Subject Alternative Name, the `serverAuth` extended key usage, RSA 2048 bits or more, SHA-2. So the server certificate is made again about every two years.
- Whoever holds the key of the root certificate can pass for any site to this iPad. Delete that key once the server certificate is made; a renewal then means a new root and a new install on the iPad.
- The installed app and its database belong to the address (scheme, name, port). The PC therefore needs a fixed name or address: an address reserved on the router, or the PC's name in `.local` (whether iPadOS resolves it on this network is to check). A changed address means an app that starts empty.
- The PC is needed to install and to update. Once the service worker is in (`tablet-installable-app`) the app opens with the PC off; until then the PC must be on at each opening.

What the app needs from the server (observed with `tablet/check-in-browser.mjs`): files served with the right types (`.mjs` and `.js` as JavaScript, `.wasm` as `application/wasm`), and an address without extension answered with its `.html` file (the export holds `budget.html` next to a `budget/` folder of partial payloads, and the app asks for `/budget`). No special response headers: Pyodide runs here without threads, so no cross-origin isolation is needed.

## To do / to investigate

- The Windows firewall must let the iPad reach that port on the private network: the owner allows it when Windows asks.
- How the root certificate reaches the iPad: the same server can hand it over plain HTTP on another port, opened in Safari, which offers to install the profile.
- Check on the iPad that the address opens over HTTPS with no warning, in Safari and from the icon (protocol in `tablet-device-test`).
- Write the steps for the owner (make the certificates, start the server, install the root certificate) where they will be read: the guide section of `tablet-installable-app`.
- Not needed while the app is served at the root of its address: a base path (`basePath` in `frontend/next.config.ts`, `WORKER_URL` in `frontend/src/lib/tablet/workerTransport.ts`, the Aide images in `frontend/src/app/aide/page.tsx`).

## Progress

- 2026-12-03: decision taken (see Context). Nothing built yet.
- 2026-12-03: `tablet/make-certificates.sh <folder> <names or addresses>` makes the root and server certificates (820 days, the root key deleted at the end), and `tablet/serve.mjs <folder> [--port 8443] [--offer <file>]` serves `frontend/out` over HTTPS, the root certificate over plain HTTP on the next port (`/racine.crt`) and, with `--offer`, one file as a download. The static server is shared with the desktop check (`tablet/static-server.mjs`). Tried on this PC only, on `localhost`: `openssl verify` and `openssl s_client` accept the chain, the pages, the Worker and the WebAssembly file come with their types, and a request cannot leave the served folder. (The `curl` of Git for Windows needs `--ssl-no-revoke` with a private root.) `tablet/check-no-private-data.mjs` now runs at the end of `npm run build:tablet`. Not done: the real certificates for the PC's name or address, the firewall, the install of the root certificate on the iPad, the steps in the guide.
- 2026-12-05: the whole chain worked on the iPad (iPadOS 27.0.1) with the server on another PC of the home network (no administrator rights on the development PC, which cannot allow Node through the firewall): the root certificate downloaded over plain HTTP on the next port, was installed as a profile and switched on in Certificate Trust Settings, then `https://<address>:8443/` opened in Safari and from the home-screen icon with no warning, the Worker, the WebAssembly file and the demo database download were served. So the private root certificate approach holds on iPadOS 27 for the address in use. Consequence: the export served must come from a build made on the development PC and copied to the serving PC (or the repository checked out there). Not checked: whether the address is reserved on the router, `.local` names, what happens when the serving PC is off (no service worker yet), the certificate renewal.
