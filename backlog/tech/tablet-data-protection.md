# Tablet: minimum protection of the real data

## Context

The owner wants a minimum of protection on the tablet from the start, not nothing, and no encryption project yet. The tablet will hold a copy of the real `compta.db` (`tablet-load-database`). Until this item is done, tests on the iPad use the fictional demo data only. Proposed minimum, from `docs/tablet-port/spec.md` section 2: the database exists only in the app's own storage, never in the repository, a hosted file or a cloud folder; the tablet has a passcode; the app never exports the file by itself. An app-level lock and encryption at rest come later. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- Find out what iPadOS does for a home-screen web app's storage when the device is locked (data protection class of WebKit storage). Not established: do not claim it before it is read from Apple or WebKit documentation.
- Confirm the minimum with the owner and write the final wording in the spec.
- Add a check that the tablet build contains no database and no private path: a test or a script on the static export that fails if a `.db` file or a configured data folder path is present. The same check serves `tablet-hosting`: write it once, in `tablet/`.
- List what is left unprotected by the minimum (someone with the unlocked tablet sees everything) and where a later app lock would go.

## Progress
