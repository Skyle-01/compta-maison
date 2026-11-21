# Tablet: keep the database as a real file that survives

## Context

The database must not live in IndexedDB: reports show WebView and Safari storage being wiped on iOS (low storage, some OS updates, a week without use for sites not on the home screen). The sources are in `docs/tablet-port/spec.md` section 5, mostly community reports, and none covers iPadOS 27. The app is a home-screen web app, so the storage is the browser's, not a native folder. The mechanism depends on `tablet-technology-research` (candidates: the origin-private file system, or the whole file saved after each write). Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- Keep the database as one file in the browser's storage and write it after each committed transaction (`db.connect()` in `backend/app/db.py` is the one commit point of the Python backend), through a temporary name and a swap so that an interrupted write leaves the previous file whole.
- Ask for persistent storage (`navigator.storage.persist()`) and record the answer on the iPad; WebKit reports disagree on whether it is granted.
- Test on the iPad: force close, reboot, low-storage warning if reproducible, and one week without opening the app. Success: no data loss and no corrupted file in any of them.
- Decide what happens when the file is lost: the app must say so in French and offer to load a database again (`tablet-load-database`), never start silently on an empty one.

## Progress
