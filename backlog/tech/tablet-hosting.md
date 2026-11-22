# Tablet: host the static app over HTTPS

## Context

A home-screen web app is installed from a web address, and service workers (offline use) need HTTPS. The tablet build (`npm run build:tablet --prefix frontend`) writes `frontend/out/`: the pages, plus `out/tablet/` (about 16 MB: Pyodide 314.0.8 trimmed to 13 packages, python-multipart, the unchanged `backend/app`, the Worker). It holds no private data: no database, no `inputs/`, no `config/` of the data folder (the guide screenshots are demo data). So it can sit on a free static host; the database never goes there. No Apple service may be involved (owner). Changing CI or deployment needs the owner's explicit approval (project and global rules). Umbrella: `backlog/feat/tablet-port.md`.

What the app needs from a host (observed on a plain static server in `tablet/check-in-browser.mjs`): files served with the right types (`.mjs` and `.js` as JavaScript, `.wasm` as `application/wasm`), nothing else. No special response headers: Pyodide runs here without threads, so no cross-origin isolation is needed.

Open choice, to make with the owner (nothing decided, nothing verified online):

- GitHub Pages: the repository already lives on GitHub, but Pages on a private repository may need a paid plan (not verified) and the repository becomes public only when the owner decides. A project page is served under `/<repository>/`, not at the root (see the sub-folder work below). Jekyll may skip folders starting with an underscore such as `_next` unless a `.nojekyll` file is published (to verify).
- Cloudflare Pages (or a similar free static host): served at the root, so no code change; needs an account with that provider, but none with Apple. Per-file size limit to check (the largest file is `pyodide.asm.wasm`, 9.6 MB).

## To do / to investigate

- Pick the host with the owner and write the choice and the reason here.
- Sub-folder hosting only (GitHub project page): the tablet build needs a base path. In `frontend/next.config.ts` add `basePath` for the tablet target (it prefixes `_next`, `next/link` and the router). Two plain strings must carry it too: `WORKER_URL` in `frontend/src/lib/tablet/workerTransport.ts` (`/tablet/worker.mjs`) and the Aide images in `frontend/src/app/aide/page.tsx` (`/aide/${src}`); the « ? » help links go through `next/link`, which adds the base path itself. The Worker itself already resolves its own files relative to its URL. Check by serving `out/` under a sub-folder.
- Decide how a build is published: manual upload, or a CI job (a CI change: approval first, see `tablet-ci-target`).
- Add the check that the published files hold no personal data (a script on `out/`: no `.db` file, no path of a data folder). Shared with `tablet-data-protection`: write it once.
- Check on the iPad that the address opens over HTTPS (protocol in `tablet-device-test`); the service worker comes with `tablet-installable-app`.

## Progress
