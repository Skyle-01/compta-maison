# Tablet: install the app like any other app

## Context

The owner wants an app that behaves like any other on the tablet: its own icon, full screen, works offline. With no Apple service allowed, that form is a progressive web app (PWA): a web app with a manifest and a service worker that the browser installs ("Add to Home Screen" on iOS, "Install app" in Chrome on Android). The same files serve both systems. Depends on the tablet build (static export, done) and `tablet-hosting`. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- A web app manifest: name, French short name, icons, `display: standalone`, landscape orientation. Whether iOS honours the manifest orientation is not verified: check on the iPad.
- A service worker that caches every file of the app so it opens offline, and an update flow: a new version is picked up and the user is told, without losing the database.
- The service worker must cache the whole export, `out/tablet/` included (about 16 MB: the Pyodide files, the wheels, the backend sources). Fill the cache with the same retries as the Worker, since the browser sometimes cancels downloads in flight (`tablet-cancelled-downloads`). The Worker already finds its files relative to its own address, so cached paths and hosted paths must match (`tablet-hosting`, sub-folder).
- Icons from the existing look, no new design.
- Check on the iPad (protocol in `tablet-device-test`): installs from Safari, opens full screen from the icon, opens in airplane mode.
- User-visible: add a French section to `docs/guide.md` on installing the app on a tablet, with its `GUIDE_ANCHORS` entry if it gets a heading of its own. It also carries what `tablet-load-database` leaves for the guide: copy `compta.db` with the PC application stopped, load it from the loading screen, replace it from Réglages, and the PC and the tablet must come from the same version.

## Progress
