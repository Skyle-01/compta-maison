# Tablet: export the database from the tablet

## Context

Before 2026-12-06 the tablet only consulted a copy of the PC database, and losing it cost one copy. Now that the tablet is edited (`tablet-edit`) it holds the only recent copy, and browser storage can be lost. A manual export is then needed. The app never exports the file by itself: the minimum protection in `docs/tablet-port/spec.md` section 2 says so, and this item must re-read it before adding an export. Later item, not part of the first version. Depends on `tablet-database-persistence`. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- A user-triggered « Exporter la base » that gives the database file to the user (download or share sheet, depends on `tablet-report-and-exports` findings). The file name carries the date.
- The matching restore: loading it through `tablet-load-database`.
- Say in the interface and in `docs/guide.md` where the exported file goes and that it holds the real data.
- Not before editing is on the table; until then, delete this item if editing is dropped.

## Progress
- 2026-12-06: owner agreed (recommended answers): the export is a button the owner presses, which gives the file out of the tablet, with a warning in the interface; the line of `docs/tablet-port/spec.md` section 2 "the app has no function that gives the file back" is rewritten when it is built; the file then replaces `compta.db` on the PC (no merge, see `tablet-sync-and-import`). It is now needed: the tablet is editable since 2026-12-06 and holds the only recent copy of its edits, with no backup. Until it exists the guide and `remaining-tests.md` tell the owner not to edit the real copy on the iPad. Next in the order agreed the same day: (b) this export, then (c) touch equivalents of the « À classer » shortcuts (`tablet-edit`).
