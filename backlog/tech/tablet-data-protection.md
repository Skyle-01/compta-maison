# Tablet: minimum protection of the real data

## Context

The owner wants a minimum of protection on the tablet from the start, not nothing, and no encryption project yet. The tablet will hold a copy of the real `compta.db` (`tablet-load-database`). Until this item is done, tests on the iPad use the fictional demo data only. Proposed minimum, from `docs/tablet-port/spec.md` section 2: the database exists only in the app's own storage, never in the repository, a hosted file or a cloud folder; the tablet has a passcode; the app never exports the file by itself. An app-level lock and encryption at rest come later. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- Find out what iPadOS does for a home-screen web app's storage when the device is locked (data protection class of WebKit storage). Not established: do not claim it before it is read from Apple or WebKit documentation.
- Write the final wording in the spec. The minimum, accepted by the owner on 2026-12-03: the iPad has a passcode; the real `compta.db` reaches it over the home network or a cable, never through a cloud folder or the host of the app; in the Files app it is put under « Sur mon iPad », not iCloud Drive, and deleted from there once loaded, so the only copy is in the app's own storage; the app has no function that gives the file back (true today: the tablet build only reads); the check `tablet/check-no-private-data.mjs` passes on every build served to the tablet; the real database is copied only after the go on the demo data.
- List what is left unprotected by the minimum (someone with the unlocked tablet sees everything) and where a later app lock would go.

## Progress

- 2026-12-03: the owner accepted the minimum as worded above. The check exists: `tablet/check-no-private-data.mjs <outDir>` fails on a database (by extension or by content), a CSV or TOML file, or a path of this PC (home folder, repository, data folder), and runs at the end of `npm run build:tablet`; it passes on the current export and fails on planted files. Left: the first to-do (what iPadOS protects when the device is locked), the spec wording, the list of what stays unprotected.
