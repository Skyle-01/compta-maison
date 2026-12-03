# Tablet: install the app like any other app

## Context

The owner wants an app that behaves like any other on the tablet: its own icon, full screen, works offline. With no Apple service allowed, that form is a progressive web app (PWA): a web app with a manifest and a service worker that the browser installs ("Add to Home Screen" on iOS, "Install app" in Chrome on Android). The same files serve both systems. Depends on the tablet build (static export, done) and `tablet-hosting`. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- A web app manifest: name, French short name, icons, `display: standalone`, landscape orientation. Whether iOS honours the manifest orientation is not verified: check on the iPad. The manifest goes out with the first publication, before the service worker: it is what makes the icon open the app on its own storage, which the storage tests need (`tablet-device-test`).
- A service worker that caches every file of the app so it opens offline, and an update flow: a new version is picked up and the user is told, without losing the database.
- The service worker is more than a list of files, because of how the export is laid out (seen in `frontend/out`): the page `/budget` is the file `budget.html`, a move between pages asks for partial payloads (`budget.txt`, `budget/__next._tree.txt`, `budget/__next._full.txt` and the like) with a `?_rsc=` query that changes, and the Aide images sit under `aide/img/`. So: answer a page address with its `.html` file, and look files up in the cache without the query. `tablet/check-in-browser.mjs` leaves requests containing `__next` or `_rsc` out of its report of server events, so a missing payload file would go unseen there: list them while writing the service worker, and add an offline pass to that script (cut the static server, open every page).
- A bad service worker stays on the device and cannot be inspected without a Mac: publish it after a first run without one, keep it small, and give it a way out (a new version takes over at the next opening; the diagnostics page shows the cached version and can unregister it).
- The service worker must cache the whole export, `out/tablet/` included (about 16 MB: the Pyodide files, the wheels, the backend sources). Fill the cache with the same retries as the Worker, since the browser sometimes cancels downloads in flight (`tablet-cancelled-downloads`). The Worker already finds its files relative to its own address, so cached paths and hosted paths must match (`tablet-hosting`, sub-folder).
- Icons from the existing look, no new design.
- Check on the iPad (protocol in `tablet-device-test`): installs from Safari, opens full screen from the icon, opens in airplane mode.
- User-visible: add a French section to `docs/guide.md` on installing the app on a tablet, with its `GUIDE_ANCHORS` entry if it gets a heading of its own. It also carries what `tablet-load-database` leaves for the guide: copy `compta.db` with the PC application stopped, load it from the loading screen, replace it from Réglages, and the PC and the tablet must come from the same version.

## Progress

- 2026-12-03: manifest and icons done, tablet build only: `tablet/app.webmanifest` (standalone, landscape) and `tablet/icons/` (the bars of the Reste chart, white on zinc-900; PNG at 180, 192 and 512 px made from `icon.svg`) are copied by `tablet/build-assets.mjs`, and `app/layout.tsx` links them only when `IS_TABLET` (the web build has no manifest link, checked). Not done: the service worker, the guide, anything on the iPad.
