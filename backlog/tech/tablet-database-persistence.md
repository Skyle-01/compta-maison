# Tablet: keep the database as a real file that survives

## Context

The database must not live in IndexedDB: reports show WebView and Safari storage being wiped on iOS (low storage, some OS updates, a week without use for sites not on the home screen). The sources are in `docs/tablet-port/spec.md` section 5, mostly community reports, and none covers iPadOS 27. The research of 2026-11-21 chose the mechanism: with Pyodide, SQLite runs on Pyodide's in-memory file system and the file lives in the browser's origin-private file system (OPFS), read and written from the Worker with `createSyncAccessHandle` (Safari on iOS 15.2 and later, Workers only). The first version is read-only, so the file is written once, when a database is loaded (`tablet-load-database`); writing after each commit comes with `feat/tablet-edit`. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- Read the file from OPFS into Pyodide's in-memory file system at start. Write it to OPFS when a database is loaded, through a temporary name and a check, so that an interrupted write leaves the previous file whole. OPFS has no atomic rename that is known to work on Safari: if `move()` is not usable on the iPad, write the new file under a new name, verify it opens, then delete the old one.
- For the edit version (later, `feat/tablet-edit`): `db.connect()` in `backend/app/db.py` is the one commit point of the Python backend; after a commit, copy the file bytes from the in-memory file system to OPFS in the same way. The database is a small file, so a whole-file copy is acceptable; measure it. Check whether `Connection.serialize()` exists in Pyodide's `sqlite3`, else read the file from the in-memory file system.
- Do not depend on `pyodide.mountNativeFS` with an OPFS handle: its documentation says a directory handle can only be obtained in Chrome, and it needs an explicit `syncfs()`. Try it only if the plain copy is too slow.
- Ask for persistent storage (`navigator.storage.persist()`) and record the answer on the iPad. WebKit says it grants the request "based on heuristics like whether the website is opened as a Home Screen Web App"; reports disagree.
- Test on the iPad: force close, reboot, low-storage warning if reproducible, one week and then one month without opening the app. Success: no data loss and no corrupted file in any of them. WebKit documents a 7-day cap on script-writable storage with a separate counter of days of use for home-screen web apps, but does not say whether OPFS is covered.
- Decide what happens when the file is lost: the app must say so in French and offer to load a database again (`tablet-load-database`), never start silently on an empty one. The PC stays the reference, so a lost file costs a new copy of `compta.db`, not the books.
- If the stack falls back to a TypeScript backend on official SQLite WebAssembly (see `tablet-backend-in-browser`), this item changes: use its `opfs-sahpool` VFS, a live SQLite file in OPFS with `importDb` and `exportFile`, one connection and so one tab only.

## Progress

- 2026-11-21: research done (spec section 5.4). Established from WebKit and SQLite documentation, not yet tried on the iPad.
