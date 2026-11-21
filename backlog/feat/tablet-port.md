# Port the app to tablets (iPad first): umbrella

## Context

The owner wants compta-maison on a tablet with the database on the tablet and the same frontend code as the desktop app: the goal is to minimise code forks. The test device is an iPad Pro 11-inch (2nd generation) on iPadOS 27.0.1. The specification is `docs/tablet-port/spec.md` (constraints, architecture options, spikes). The work is split in the items listed below, one file each. This file keeps the decisions and the cross-session progress; delete it, with the items it lists, when the port is done.

Working notes for every session:

- The owner runs another project on ports 8000 and 5174: use other ports for any server started here.
- Read the spec first; do not re-open a decision listed below without a new fact.
- Facts about iOS and WebKit in the spec come from older OS versions: re-check them on the device.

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

## Items

Order is a suggestion, not a priority. Items marked "later" are listed so that nothing is lost.

First: `tech/tablet-transport-seam`. The technology research is done and its item deleted, the result is spec section 5.

Then, with Pyodide as the working stack until the iPad test confirms it: `tech/tablet-backend-in-browser`, `tech/tablet-database-persistence`, `tech/tablet-hosting`, `tech/tablet-data-protection`, `tech/tablet-platform-adapters`, `feat/tablet-installable-app`, `feat/tablet-all-views-landscape`, `feat/tablet-load-database`, `tech/tablet-device-test` (the protocol used by the others), `tech/tablet-ci-target`.

Later: `feat/tablet-report-and-exports`, `feat/tablet-database-backup`, `feat/tablet-edit`, `feat/tablet-sync-and-import`, `feat/tablet-android`.

## Progress

- 2026-11-21: spec written and tuned over two rounds of questions with the owner. Facts checked: one `fetch` seam in `api.ts`; Next rewrite and the Aide route handler need work for a static export; backend is stdlib plus fastapi/pydantic (about 4.4k lines of code); the `casefold` SQLite function has no native-plugin equivalent; IndexedDB must not hold the database; pydantic-core has Pyodide wheels, FastAPI under Pyodide unconfirmed; Tauri 2 and Capacitor need macOS and Xcode for iOS, so they are out on iOS.
- 2026-11-21: work split into 17 backlog items.
- 2026-11-21: technology research done (item deleted, result in spec section 5). Recommendation (accepted, see the Decisions): Pyodide in a Worker with the database file in OPFS; fall-back TypeScript on official SQLite WebAssembly (a full fork, the owner's call); Rust rewrite not recommended. Facts that change earlier notes: FastAPI and `pydantic_core` are in the Pyodide 314 distribution; `casefold` is also used in the Python logic, not only in SQL; the 33 routes are sync `def` and need a thread-pool shim; `TestClient` cannot run in Pyodide; Pyodide ships older pydantic, FastAPI and Starlette than the desktop venv. Nothing runs on the iPad yet.
- 2026-11-22: work is on the branch `feat/tablet-port` (owner's choice, merged to `main` only after the iPad go or no-go). Done: transport seam (`tech/tablet-transport-seam`, commit `07602fe`), Pyodide spike on desktop with parity on 26 GET routes and the Worker in headless Edge (`tech/tablet-backend-in-browser`). Next: find the cause of the intermittent first-load failure, then OPFS storage and the "load a database" screen, then the iPad test page and the hosting choice.
