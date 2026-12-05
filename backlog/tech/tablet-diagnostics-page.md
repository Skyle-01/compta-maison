# Tablet: an on-screen diagnostics page for the iPad

## Context

The iPad test (`tablet-device-test`) needs numbers that today only reach the browser console: the Worker's start-up timings and its `retries` (logged as `[tablette] démarrage du backend` by `frontend/src/lib/tablet/workerTransport.ts`), the storage answers, errors. There is no Mac (owner decision: nothing goes through Apple), and Safari's Web Inspector for an iPad runs from macOS, so the console of the iPad is out of reach. Reaching it from Windows through a third-party tool is not verified and should not be assumed. So the numbers must be readable on the screen of the iPad itself. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- A page in the tablet build (a route of its own, not listed in the Nav) that shows, with the date. An app opened from the home-screen icon has no address bar, so the page needs a link inside the app: in Réglages « Base de la tablette », and on the screen that asks for a database (the Worker may fail before any page works).
  - the system: user agent, screen and window size, `crossOriginIsolated`, and whether the app runs from the home-screen icon or in a Safari tab (the `display-mode: standalone` media query), because the two do not share their storage;
  - the Worker start-up timings and `retries` (keep them in the page's memory when the Worker posts them, so the page does not depend on the console);
  - the storage: `navigator.storage.estimate()`, `navigator.storage.persisted()`, and the answer of `navigator.storage.persist()` (see `tablet-database-persistence`);
  - the database: loaded or not, its size, the size of the OPFS files;
  - the last Worker error, as text.
- A button that copies the whole report as text, so it can be pasted into a note or a message.
- A « Recharger » button: an installed app has no reload control, and the reload count matters for `tablet-cancelled-downloads`.
- Today a failure of the Worker reaches the pages as the raw text of the exception (`String(e)` in `tablet/worker.mjs`, English or a Python message): the page shows that text as it is, it is the one place where it is wanted.
- Read-only like the rest: it changes nothing and exports no data of the database (sizes only, no content): check it against the minimum protection in `docs/tablet-port/spec.md` section 2.
- A vitest file for any pure formatting helper (project rule). The page itself is not unit tested (the UI moves too fast, see `.claude/CLAUDE.md`).
- A line in `docs/guide.md` only if the page stays in the product; it can also be removed once the iPad question is closed.

## Progress

- 2026-12-03: page written, `/diagnostic` (`frontend/src/app/diagnostic/page.tsx`, text built by `lib/tablet/diagnostics.ts`, tested). It shows the system (with "opened from the home-screen icon"), the start-up steps and retries with the time since the page was opened, the last Worker error, the database (loaded, problem), the storage (used, quota, persistent or not) and the files the app keeps with their sizes; buttons « Copier le rapport », « Recharger » and « Demander le stockage persistant ». Linked from Réglages « Base de la tablette » and from the screen that asks for a database; `TabletDatabaseGate` lets it through whatever the state of the database. The system and the storage show at once, the rest when the backend has started. On the web target the page only says it is for the tablet. Checked in headless Edge with and without a database. 2026-12-05: read on the iPad Pro 11-inch 2nd generation (iPadOS 27.0.1), four reports copied from it (see `tablet-device-test`): the page opens in a Safari tab and from the icon, tells which of the two it is, and every field is filled. The service worker section (state, caches, last error, a button to remove it) exists since 2026-12-05, checked on desktop only. Left: read it on the iPad (`tablet-installable-app`).
