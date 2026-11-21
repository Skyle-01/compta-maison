# Tablet: export the database from the tablet

## Context

While the tablet only consults a copy of the PC database, losing it costs one copy. As soon as the tablet is edited (`tablet-edit`) it holds the only recent copy, and browser storage can be lost. A manual export is then needed. The app never exports the file by itself (`tablet-data-protection`). Later item, not part of the first version. Depends on `tablet-database-persistence`. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- A user-triggered « Exporter la base » that gives the database file to the user (download or share sheet, depends on `tablet-report-and-exports` findings). The file name carries the date.
- The matching restore: loading it through `tablet-load-database`.
- Say in the interface and in `docs/guide.md` where the exported file goes and that it holds the real data.
- Not before editing is on the table; until then, delete this item if editing is dropped.

## Progress
