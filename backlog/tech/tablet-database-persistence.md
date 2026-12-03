# Tablet: keep the database as a real file that survives

## Context

The database must not live in IndexedDB: reports show WebView and Safari storage being wiped on iOS (low storage, some OS updates, a week without use for sites not on the home screen). The sources are in `docs/tablet-port/spec.md` section 5, mostly community reports, and none covers iPadOS 27. The mechanism: SQLite runs on Pyodide's in-memory file system and the file lives in the browser's origin-private file system (OPFS), read and written from the Worker with `createSyncAccessHandle` (Safari on iOS 15.2 and later, Workers only).

Done on desktop Edge (details in Progress): `tablet/opfs-store.mjs` writes a new database under a new name, reads it back, switches a pointer file and deletes the old one; `tablet/worker.mjs` copies the file into memory at start; with no usable file the app shows the loading screen (`tablet-load-database`) and never starts on an empty database. The first version is read-only, so nothing is written back after the load. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- Persistent storage: read on the iPad whether `navigator.storage.persist()` is granted (asked after a database is loaded, see Progress). WebKit says it grants the request "based on heuristics like whether the website is opened as a Home Screen Web App"; reports disagree. Show the answer on `tablet-diagnostics-page`.
- Test on the iPad: force close, reboot, low-storage warning if reproducible, one week and then one month without opening the app. Success: no data loss and no corrupted file in any of them. WebKit documents a 7-day cap on script-writable storage with a separate counter of days of use for home-screen web apps, but does not say whether OPFS is covered. (Protocol in `tablet-device-test`.)
- Check on the iPad that `createSyncAccessHandle`, `dir.keys()` and `removeEntry` behave as on Edge (the store was only run on Edge).
- Measure the whole-file copy into memory on a real database (the demo one is 128 KB); it is read at each start.
- For the edit version (`tablet-edit`): `db.connect()` in `backend/app/db.py` is the one commit point of the Python backend; after a commit, save the bytes with `saveDatabase` in the same way. Check whether `Connection.serialize()` exists in Pyodide's `sqlite3`, else read the file from the in-memory file system. A whole-file copy per commit is acceptable for a small file; measure it.
- Do not depend on `pyodide.mountNativeFS` with an OPFS handle: its documentation says a directory handle can only be obtained in Chrome, and it needs an explicit `syncfs()`. Try it only if the plain copy is too slow.
- If the stack falls back to a TypeScript backend on official SQLite WebAssembly (see `tablet-backend-in-browser`), this item changes: use its `opfs-sahpool` VFS, a live SQLite file in OPFS with `importDb` and `exportFile`, one connection and so one tab only.

## Progress

- 2026-11-21: research done (spec section 5.4). Established from WebKit and SQLite documentation, not yet tried on the iPad.
- 2026-11-22 (branch `feat/tablet-port`): read-only persistence done on desktop Edge, not tried on the iPad. `tablet/opfs-store.mjs` (Worker only) writes a new database under a new name (`compta-<time>.db`) with `createSyncAccessHandle`, reads it back and compares it byte for byte, then rewrites a tiny pointer file (`current-database.txt`) and deletes the old file; so no OPFS rename is needed and a crash at any step leaves the previous database whole (an orphan file is removed by the next save; an unreadable pointer counts as "no database", never as an empty one). At start the Worker copies the file into Pyodide's in-memory file system; nothing is written back (read-only). Checked by `tablet/check-in-browser.mjs`: the database is still there after a reload, after replacing it, and after a forced close of the browser process (same profile, new process). Not done: `navigator.storage.persist()` and its answer on the iPad, the iPad survival tests (force close, reboot, a week), the write-back after each commit for `feat/tablet-edit`, a measure of the whole-file copy on a real database.
- 2026-12-03: the pointer file is no longer emptied before it is rewritten (`writeWholeFile` in `tablet/opfs-store.mjs` writes, then cuts the file to the written length), and `components/DatabaseLoader.tsx` asks for persistent storage (`navigator.storage.persist()`) after a database is loaded; the diagnostics page shows whether it was granted and has a button to ask again. On desktop Edge only.
