# Tablet: put a copy of compta.db on the tablet

## Context

The first data on the tablet is a copy of the desktop database, moved by hand (owner). It is a one-way copy: the PC stays the reference and the tablet consults, so the two diverge as soon as either is edited. Nothing may go through Apple, so no iCloud Drive. The file is the real private data: this item comes after `tablet-data-protection`. The desktop file lives in the data folder (`compta.db`, see `.claude/CLAUDE.md`). Depends on `tablet-database-persistence`. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- A screen to pick a database file (the file picker of the browser) and load it into the tablet's storage. Before replacing an existing database, ask for confirmation in French.
- Check the file is a compta database with the schema of the installed code (the same `init_db` schema; there is no migration code by project rule). A wrong or older file gives a French message that says what to do, and nothing is replaced.
- How the file reaches the iPad without iCloud: a file served from the PC on the local network and picked in the browser, or an SMB share opened in the Files app. Neither is verified on iPadOS 27: test both and keep the simpler one.
- Copy the file from the PC with the backend stopped, so it is consistent. Write that in the guide.
- User-visible: a French section in `docs/guide.md`.

## Progress
