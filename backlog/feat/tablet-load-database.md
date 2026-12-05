# Tablet: put a copy of compta.db on the tablet

## Context

The first data on the tablet is a copy of the desktop database, moved by hand (owner). It is a one-way copy: the PC stays the reference and the tablet consults, so the two diverge as soon as either is edited. Nothing may go through Apple, so no iCloud Drive. The file is the real private data: the minimum protection is written in `docs/tablet-port/spec.md` section 2 and must be followed when loading the real database; tests use the demo database until the owner agrees to copy it. The desktop file lives in the data folder (`compta.db`, see `.claude/CLAUDE.md`). Umbrella: `backlog/feat/tablet-port.md`.

Done on desktop Edge (details in Progress): the loading screen, the refusal in French of a file that is not SQLite or has another schema, the replacement from Réglages with a confirmation, the reload on the new file.

## To do / to investigate

- How the file reaches the iPad without iCloud: a file served from the PC on the local network and picked in the browser, or an SMB share opened in the Files app. Neither is verified on iPadOS 27: test both and keep the simpler one. Also check on the iPad that the file picker of the browser lists the file (only the Edge file input was exercised).
- Check on the iPad that a picked file is read: WebKit stops giving a picked file 60 seconds after the choice ([WebKit bug 228683](https://bugs.webkit.org/show_bug.cgi?id=228683)), which is why the file is read at once (see Progress).
- Say in the interface (done, in French on both screens) and in `docs/guide.md` (not done) that the PC application must be stopped while the file is copied, so it is consistent. The guide section waits for `tablet-installable-app`, since the guide must first say how to install the app: write both together.
- A very large database: the file is read whole into memory in the page and again in the Worker. Measure with a real database before the real copy, and show progress if loading is slow.
- Only a database with exactly the schema of the installed code is accepted (no migration code, by project rule): say in the guide that the PC and the tablet app must come from the same version.

## Progress
- 2026-11-22 (branch `feat/tablet-port`): the screen exists. With no database the tablet build shows "Charger la base de données" (`components/TabletDatabaseGate.tsx`, a file input in `components/DatabaseLoader.tsx`); Réglages has "Base de la tablette" (`TabletDatabaseSection.tsx`) that replaces it after a French confirmation. The Worker refuses a file that is not SQLite or whose tables and columns differ from the ones the installed `init_db` builds (`check_database` in `tablet/bridge.py`: it builds the reference schema with the same `init_db`, no second copy), with a French message, and stores nothing; after a good file the page reloads on it. All checked in headless Edge (`tablet/check-in-browser.mjs`). Not done: how the file reaches the iPad (local network file served from the PC, or an SMB share: neither tried), the French section of `docs/guide.md` (left for `feat/tablet-installable-app`, since the guide must first say how to install the app), a size limit or progress for a large database, the data protection minimum (`tech/tablet-data-protection`) before the real database is copied.
- 2026-12-03: `components/DatabaseLoader.tsx` reads the chosen file before it resets the input and before the confirmation box, with a French message when the file cannot be read. For bringing the file to the iPad, `tablet/serve.mjs --offer <file>` hands one file as a download over HTTPS on the home network; not tried on the iPad.
