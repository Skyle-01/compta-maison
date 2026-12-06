# Port the app to tablets (iPad first): umbrella

## Context

The owner wants compta-maison on a tablet with the database on the tablet and the same frontend code as the desktop app: the goal is to minimise code forks. The test device is an iPad Pro 11-inch (2nd generation) on iPadOS 27.0.1. The specification is `docs/tablet-port/spec.md` (constraints, architecture options, spikes). The work is split in the items listed below, one file each. This file keeps the decisions and the cross-session progress; delete it, with the items it lists, when the port is done.

Working notes for every session:

- The owner runs another project on ports 8000 and 5174: use other ports for any server started here.
- Read the spec first; do not re-open a decision listed below without a new fact.
- Facts about iOS and WebKit in the spec come from older OS versions: re-check them on the device.
- There is no Mac, so no Safari Web Inspector for the iPad: every number from the device must be readable on its screen (the diagnostics page, built and read on the iPad).
- The desktop check of the whole tablet build is `tablet/check-in-browser.mjs` (headless Edge, demo database); it says nothing about WebKit.
- An app installed on the home screen keeps its storage apart from Safari's ([WebKit tracking prevention](https://webkit.org/tracking-prevention/), [web.dev](https://web.dev/articles/storage-for-the-web); older sources, to confirm on iPadOS 27). So a database loaded in a Safari tab is not in the installed app, and only a test started from the icon says anything about storage.

## Decisions

- 2026-11-21: database on the tablet, same frontend code, maximum shared code, iOS tested first, imports and sync out of scope (owner).
- 2026-11-21: landscape only (YAGNI).
- 2026-11-21: first data is a copy of the desktop `compta.db`, moved by hand. The PC stays the reference, the tablet consults.
- 2026-11-21: a minimum of data protection from the start, not nothing. Fictional demo data until it is in place.
- 2026-11-21: nothing goes through Apple, ever: no Mac, no account, no App Store, no TestFlight, no signing. Personal use only. So no IPA.
- 2026-11-21: the app is a progressive web app (PWA) installed from the browser: own icon, full screen, offline, like any app. The same files serve iOS and Android.
- 2026-11-21: Android is deferred, an emulator only if cheap. No Android tablet.
- 2026-11-21: end goal is the features of the current web app, no more and no less. The first version is read-only and shows every page.
- 2026-11-21: cold start under 10 seconds on the iPad is the bar for any in-browser backend; static files on a free HTTPS host; the app opens offline after the first install.
- 2026-11-21: the technology stack was left open for a research session. Pyodide (Python in the browser) and a Rust backend as WebAssembly were candidates, not choices. Superseded by the decision of the same day below.
- 2026-11-21: after the research and an independent spec review, the owner accepted the recommendations: Pyodide in a Web Worker with the database file in OPFS is the working stack, subject to the iPad test; the TypeScript fall-back (a full fork) is not decided in advance; order of work: transport seam, then the Pyodide spike on desktop, then the iPad test page; working assumptions in spec section 5.5. The static host is still to choose.

- 2026-12-03: no third-party host and nothing over the internet (owner): the PC serves the static files over HTTPS on the home network, with a certificate made on the PC and trusted on the iPad. This replaces "static files on a free HTTPS host" of 2026-11-21; the rest of that decision stands. Details in `tech/tablet-hosting`.
- 2026-12-05: go for Pyodide in a Web Worker with the database in OPFS (owner), after the offline run on the iPad: backend ready in 6.3 to 7.4 s from the page opening in eight starts (fresh install, force close, restart once settled, offline and online), the app opens in airplane mode from the icon, the database survives a force close and a restart, persistent storage granted in the installed app (figures in `tech/tablet-device-test`). The TypeScript fall-back is not needed. Not measured yet and still open in their items: back after some hours, a week without opening, the update of an installed app, memory and `recompute_all`; a failure there re-opens the question.
- 2026-12-03: after the audit, no decision is re-opened. The bar of 10 seconds applies to any opening after iPadOS has discarded the app, measured in three cases (fresh install, force close, back after some hours). The data protection minimum is accepted as worded in `tech/tablet-data-protection`. The manifest and the diagnostics page go out before the service worker.

## Items

Order is a suggestion, not a priority. Items marked "later" are listed so that nothing is lost.

Done and deleted: the technology research (result in spec section 5), the transport seam and the minimum data protection (final wording and what stays unprotected in spec section 2, 2026-12-05), the HTTPS hosting from the PC and the diagnostics page (2026-12-06).

Open, with Pyodide as the working stack until the iPad test confirms it: `tech/tablet-backend-in-browser`, `tech/tablet-database-persistence`, `tech/tablet-cancelled-downloads`, `tech/tablet-platform-adapters`, `feat/tablet-installable-app`, `feat/tablet-all-views-landscape`, `feat/tablet-load-database`, `tech/tablet-device-test` (the protocol used by the others), `tech/tablet-ci-target`.

Order agreed with the owner on 2026-12-03, after the audit: the small fixes the audit found and the diagnostics page with the web app manifest, the HTTPS server on the home network and a first run on the iPad (does Pyodide start, the timings), then the offline service worker and the storage tests from the home-screen icon. The result is the go or no-go for the stack, decided before the rest of the product work (landscape layout, guide, CI) and before the real database is copied.

Later: `feat/tablet-report-and-exports`, `feat/tablet-database-backup`, `feat/tablet-edit`, `feat/tablet-sync-and-import`, `feat/tablet-android`.

## Progress

- 2026-11-21: spec written and tuned over two rounds of questions with the owner. Facts checked: one `fetch` seam in `api.ts`; Next rewrite and the Aide route handler need work for a static export; backend is stdlib plus fastapi/pydantic (about 4.4k lines of code); the `casefold` SQLite function has no native-plugin equivalent; IndexedDB must not hold the database; pydantic-core has Pyodide wheels, FastAPI under Pyodide unconfirmed; Tauri 2 and Capacitor need macOS and Xcode for iOS, so they are out on iOS.
- 2026-11-21: work split into 17 backlog items.
- 2026-11-21: technology research done (item deleted, result in spec section 5). Recommendation (accepted, see the Decisions): Pyodide in a Worker with the database file in OPFS; fall-back TypeScript on official SQLite WebAssembly (a full fork, the owner's call); Rust rewrite not recommended. Facts that change earlier notes: FastAPI and `pydantic_core` are in the Pyodide 314 distribution; `casefold` is also used in the Python logic, not only in SQL; the 33 routes are sync `def` and need a thread-pool shim; `TestClient` cannot run in Pyodide; Pyodide ships older pydantic, FastAPI and Starlette than the desktop venv. Nothing runs on the iPad yet.
- 2026-11-22: work is on the branch `feat/tablet-port` (owner's choice, merged to `main` only after the iPad go or no-go). Done: the transport seam, the Pyodide backend in a Worker with parity on 26 GET routes and the 11 pages opening in headless Edge, the database kept in OPFS and loaded from a screen.
- 2026-11-22: backlog refreshed. Transport seam item deleted (done; the web target was checked unchanged: lint, vitest, build, and the 11 pages plus a real write in headless Edge on `next start` with a demo backend on other ports). New items: `tech/tablet-diagnostics-page` (numbers on the iPad screen, no Mac) and `tech/tablet-cancelled-downloads` (Chromium cancels downloads after a reload, worked around by retries). Open questions are recorded where they belong: host and sub-folder base path in `tech/tablet-hosting`, the library-version job and Python 3.14 in `tech/tablet-ci-target`, the iPad protocol in `tech/tablet-device-test`.
- 2026-12-03: branch rebased on `main`. Checked after the rebase: `npm run build --prefix frontend` (web target, run by the owner, green), `npm run build:tablet` (green) and `tablet/check-in-browser.mjs` on a fresh demo database (exit code 0, every check passed, backend up 4.1 to 7.6 s after the Worker starts, no retry). Not run again yet: pytest, ruff, lint, vitest.
- 2026-12-03: after the audit, done on desktop and recorded in each item: the three fixes (schema checked at start, file read before the confirmation, pointer written in one go), the diagnostics page, the manifest and icons, the check for private data in the export, the certificate script and the HTTPS server for the home network. Checks after these changes, each run as its own command: pytest (488 passed), `ruff check` and `ruff format --check`, frontend lint, vitest (211 passed), `npm run build`, `npm run build:tablet`, `tablet/check-in-browser.mjs` (22 checks, exit code 0), and the web app on the demo database in headless Edge (11 pages, no manifest on the web target; 6 runs out of 6 once uvicorn kept its connections longer, see `bug/proxy-socket-hang-up`). Nothing has run on the iPad yet. Next: the real certificates and the first run on the iPad, then the service worker; the WebKit pass on Windows (Playwright, outside the repository) was agreed and not done.
- 2026-12-03: audit of the choices by a reviewer with no history (the owner allowed re-opening any decision for it). No finding against Pyodide in a Worker, the database in OPFS, the web app without Apple, module Workers, the synchronous file handle, file types or the cache size, all on paper: nothing ran in WebKit. Findings, each checked against the code and recorded in its item: the installed app's storage is apart from Safari's, so the diagnostics page needs a link inside the app and storage tests must start from the icon (`tech/tablet-device-test`, `tech/tablet-diagnostics-page`); the schema of the stored database is checked when a file is loaded but not at start, so an updated app would run on an older database (`tech/tablet-backend-in-browser`); the start-up cost is paid each time iPadOS has discarded the app, not only after a force close (same item, with the levers); the offline service worker needs address rules for the export (`feat/tablet-installable-app`); the pointer file is emptied before it is rewritten (`tech/tablet-database-persistence`); the chosen file is read after a confirmation box, and WebKit stops giving a picked file after 60 seconds (`feat/tablet-load-database`).
