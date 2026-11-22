# Tablet: an on-screen diagnostics page for the iPad

## Context

The iPad test (`tablet-device-test`) needs numbers that today only reach the browser console: the Worker's start-up timings and its `retries` (logged as `[tablette] démarrage du backend` by `frontend/src/lib/tablet/workerTransport.ts`), the storage answers, errors. There is no Mac (owner decision: nothing goes through Apple), and Safari's Web Inspector for an iPad runs from macOS, so the console of the iPad is out of reach. Reaching it from Windows through a third-party tool is not verified and should not be assumed. So the numbers must be readable on the screen of the iPad itself. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- A page in the tablet build (a route of its own, reachable by typing its address, not listed in the Nav) that shows, with the date:
  - the system: user agent, screen and window size, `crossOriginIsolated`;
  - the Worker start-up timings and `retries` (keep them in the page's memory when the Worker posts them, so the page does not depend on the console);
  - the storage: `navigator.storage.estimate()`, `navigator.storage.persisted()`, and the answer of `navigator.storage.persist()` (see `tablet-database-persistence`);
  - the database: loaded or not, its size, the size of the OPFS files;
  - the last Worker error, as text.
- A button that copies the whole report as text, so it can be pasted into a note or a message.
- Read-only like the rest: it changes nothing and exports no data of the database (sizes only, no content): check it against `tablet-data-protection`.
- A vitest file for any pure formatting helper (project rule). The page itself is not unit tested (the UI moves too fast, see `.claude/CLAUDE.md`).
- A line in `docs/guide.md` only if the page stays in the product; it can also be removed once the iPad question is closed.

## Progress
