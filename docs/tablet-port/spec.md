# Tablet port: specification (first draft)

Status: first draft, 2026-11-21. Nothing here is decided except section 2 (the owner's decisions). Sections 5 and 6 are proposals to be confirmed or killed by the spikes of section 7. Progress and session log: `backlog/feat/tablet-port.md`.

## 1. Goal

Run compta-maison on an iPad (and later on Android tablets), installed on the device (a web app on the home screen for iOS, see section 2; an APK for Android if it is ever done), with the database on the tablet and **the same frontend code as the desktop app**. The measure of success is the number of code forks: the fewer lines that exist twice, the better.

## 2. Owner decisions (2026-11-21)

- The database lives on the tablet. The tablet must work without the PC.
- Maximum code shared with the desktop app; the frontend is the same code, not a rewrite.
- All platforms are targeted by the design, iOS is the one tested first (the owner has an iPad).
- Importing statements into the tablet, and syncing with the PC, come later and are out of scope for the first milestones.
- Desktop stays the reference: nothing in this port may degrade or fork the desktop behaviour.
- Landscape only for now (YAGNI). Portrait is a later item if ever needed.
- First data on the tablet: a copy of the desktop `compta.db`, put there by hand (file transfer), not an import. The copy is one-way: the two databases diverge as soon as either is edited, and a real sync is a later item.
- Protection of the real data: a minimum from the start, not nothing. Proposed minimum (to be checked in spike 4): the database is only in the app's own storage, never in the repository or a cloud folder, the tablet has a passcode, and the app does not export the file by itself. An app-level lock and encryption at rest come later. Until the minimum is in place, spikes use the fictional `data/demo` data only.
- No Mac and no Apple account of any kind, and nothing ever goes through Apple's services (App Store, TestFlight, developer program, Apple ID signing). Personal use only, no store publication. Consequence: an IPA cannot be installed, because iOS runs only signed apps and signing needs Apple. On iOS the app is therefore a progressive web app (PWA): a web app installed from Safari with "Add to Home Screen", which gets its own icon, opens full screen without the browser bars and works offline, so for the user it behaves like any other app. The same files install on Android from Chrome, so one form serves both systems. Android has no signing limit (an APK can also be installed by hand) but is not a target for now: no tablet, an emulator only if it costs little.
- End goal: the same features as the current web app, no more and no less. The first version is read-only.
- Accepted as recommended (owner, 2026-11-21): cold start under 10 seconds on the iPad is the bar for Pyodide, the static files are hosted over HTTPS on a free static host, the PC is the reference database after the copy and the tablet consults, the app opens offline after the first install.
- First real use: consult every view (the point of the app). Statement import is not a subject of this port.
- The technology stack stays open. The next session is a research session on the options best suited to one shared codebase deployed everywhere, under the constraints of this section. Pyodide and Rust are candidates, not choices.

## 3. Words used below

- **WebView**: the web browser engine embedded in a native app. On iOS it is WKWebView (Safari's engine), on Android it is the system WebView (Chrome's engine). A "hybrid app" is a web app shown in a WebView inside a native shell.
- **Capacitor**: a tool that wraps a web app (HTML/JS files) in an iOS and an Android native project, and gives the JS code access to native features (files, share sheet, SQLite) through plugins.
- **Static export**: Next.js can build the frontend as plain HTML/JS/CSS files with no Node server (`output: "export"`). A hybrid app can only ship such files.
- **Pyodide**: CPython compiled to WebAssembly, so Python code runs inside a WebView with no server. It is a real CPython (including `sqlite3`), not a rewrite.

## 4. What the codebase looks like today (facts, checked 2026-11-21)

- The frontend talks to the backend through **one** `fetch(path, init)` call, in `frontend/src/lib/api.ts` (`request()`, line ~427). That is the single seam to swap. Exceptions to check: links and downloads that use a URL directly (`transactionsExportUrl`, the config and statement exports), the multipart upload of the Import page, and the Aide images.
- `/api/*` reaches the backend through a Next **rewrite** (`frontend/next.config.ts`). Rewrites do not exist in a static export, so the tablet build must not rely on them.
- Server-side bits in the frontend: only one route handler, `app/aide/img/[name]/route.ts`. A static export accepts a route handler only when it is marked `force-static`, and a dynamic route needs `generateStaticParams()` (Next doc: `node_modules/next/dist/docs/01-app/02-guides/static-exports.md`, "Unsupported Features"). 11 of the 12 pages are client pages; the Aide page (`app/aide/page.tsx`) is a server component that reads `docs/guide.md` through `node:fs`, which a static export would run once at build time (to check in the transport seam item).
- The backend is about 5.2k lines of Python in `backend/app` (4.4k without blank lines and comment-only lines) plus about 0.7k of scripts, with 5.9k lines of pytest (counted 2026-11-21). Runtime dependencies: `fastapi`, `uvicorn`, `python-multipart`, and `pydantic` (through FastAPI). Everything else is the standard library (`sqlite3`, `csv`, `tomllib`, `hashlib`, `datetime`, `re`, `unicodedata`).
- The backend leans on SQLite features beyond plain SQL: a view (`transaction_parts`), partial unique indexes, and a **Python function registered in SQLite** (`casefold`, `db.connect()`), used by the external-savings deposit match. Plain SQLite `lower()` only folds ASCII, so it is not a substitute for French accents.
- The money logic that must stay exactly the same on every platform: the frozen import hash (`_row_hash`), the paycheck-anchored budget months, transfer pairing, rule application and the averages. The pytest suite pins it.
- Paths: the data folder holds `compta.db`, `config/`, `inputs/` and `backups/`. On a tablet there is no user-chosen folder: the app sandbox is the data folder, so the `DataDirGate` setup screen has to be skipped on that target.
- The UI is **desktop-only** today (checked at about 1400 px; the Nav must fit `max-w-5xl` on one line). Test device: an iPad Pro 11-inch, 2nd generation (2020), on iPadOS 27.0.1. Its landscape size is about 1194 x 834 CSS px and it has about 6 GB of memory (both from memory of Apple's specifications, to be checked on the device), which bounds what Pyodide can load. The Android tablet is still to be given. That OS version is recent, so every WebKit behaviour cited in this spec (storage persistence, WebAssembly, home-screen web apps) comes from older versions and is re-checked on the device in spike 4.

## 5. Architecture options for the backend

The frontend part is the same in every option (section 6). The real decision is **where the backend logic runs on the tablet**. Candidates:

| Option | What runs on the tablet | Backend fork | Main risk |
| --- | --- | --- | --- |
| A. TypeScript port | `core/` and the routes rewritten in TS over a native SQLite plugin | Full fork: two implementations of all the money logic, the 5.9k lines of tests rewritten or duplicated | Divergence over time (the exact thing the owner wants to avoid); `casefold` has no SQLite equivalent |
| B. Pyodide in the WebView | The existing Python backend, in a Web Worker, called in-process (no HTTP server) | None: same Python, same pytest suite | Startup time and size, persistence of the DB file, WebView memory limits, version compatibility |
| C. Embedded native CPython | CPython linked in the native app (Chaquopy on Android, the BeeWare/CPython iOS support on iOS) | None in the Python code, but one native shell per OS | iOS: compiled extensions (pydantic-core is Rust) must be rebuilt and repackaged as frameworks; I found no source confirming an iOS build of pydantic-core |
| D. Remote backend (PC or NAS) | Nothing: the tablet is a client | None | Rejected by the owner (database on the tablet) |
| E. Rust rewrite (Tauri 2) | The backend rewritten once in Rust, running natively in a Tauri app that shows the same web frontend; SQLite through Rust | None if the Rust backend also replaces the Python one on desktop (one implementation everywhere); a fork if Python stays | A rewrite of about 4.4k lines of code plus 5.9k lines of tests; the frozen import hash (floats formatted by Python) and the `casefold` match must be reproduced exactly, the golden hash tests pin the first; the iOS build needs a Mac |

Option E is the only one that justifies a big refactor: it is not a port of the Python code, it replaces it. It keeps the "one backend" goal only if desktop moves to Rust too. Tauri 2 supports iOS and Android targets and reuses a web frontend, but `tauri ios init` and the iOS build exist only on macOS ([Tauri prerequisites](https://v2.tauri.app/start/prerequisites/)). It stays a candidate for later, after spike 2 shows whether B is good enough.

Because iOS can only be reached as a home-screen web app (section 2), the native-shell options C and E are not available on iOS: they only remain for Android. That strengthens B, or any option that runs in the browser engine: a Rust or other compiled backend would have to run as WebAssembly in the page, not natively. The research session re-opens this whole table.

Provisional recommendation: **B**, because it is the only option that keeps one Python backend and one test suite for all platforms, and it needs no per-OS native Python build. It is a hypothesis: spike 2 (section 7) decides it. Fall-back order if B fails: C for Android only plus A or C for iOS, to be re-discussed then.

Facts for B (sources checked 2026-11-21):

- Pyodide ships Python wheels for `pydantic-core` ([Pydantic: emscripten wheels](https://pydantic.dev/articles/emscripten-wheels-pydantic)), so `pydantic` and `fastapi` (pure Python) should install. FastAPI under Pyodide is **not confirmed** by any source I found: spike 2 must prove it, or fall back to calling the route functions without the ASGI stack.
- `sqlite3` is a separate Pyodide package since 0.22, loaded explicitly ([Pyodide packages](https://pyodide.readthedocs.io/en/stable/usage/packages-in-pyodide.html)).
- Only the in-memory filesystem is guaranteed in every Pyodide runtime; IndexedDB persistence (IDBFS) is not guaranteed ([Pyodide JS API](https://pyodide.readthedocs.io/en/stable/usage/api/js-api.html)).

Facts for the storage question, which shapes B:

- **Do not keep the database in IndexedDB.** Reports show WebView IndexedDB being wiped on iOS (low storage, some iOS upgrades, reboot or forced close in some apps) and Capacitor apps losing user data ([WebKit bug 277615](https://bugs.webkit.org/show_bug.cgi?id=277615), [Apple forum](https://developer.apple.com/forums/thread/750682), mostly community reports, not Apple documentation). For household financial data that is unacceptable.
- So the `.db` file must live in a real file that survives, not in IndexedDB. The app is a home-screen web app (section 2), so that means the browser's origin-private file system or an equivalent, to be chosen by the research and confirmed on the iPad. With Pyodide: SQLite runs on its in-memory filesystem, and after each committed write transaction the file bytes are saved to that file (write to a temporary name, then rename). `db.connect()` already commits in one place, which is the natural hook.
- A native shell would keep the file in the app's documents folder (Capacitor's Filesystem plugin, or `@capacitor-community/sqlite`, [repository](https://github.com/capacitor-community/sqlite), for a TypeScript port). That is not available on iOS (no Apple signing), so it only matters for Android, later.

## 6. Frontend: one codebase, one build flag

Principle: **one source tree, two build targets** (`web`, the current Next server, and `tablet`, a static export), selected by one build-time setting. No `if (tablet)` scattered in pages.

1. **Transport seam.** `request()` in `api.ts` calls a `transport(path, init)` function. On `web` it is `fetch` (today's behaviour, unchanged). On `tablet` it sends the request to the local backend worker and rebuilds a `Response`. Pages and all other `lib/` code are untouched. This is the only mandatory change to shared code.
2. **Static export for the tablet target.** `output: "export"` only when the target is `tablet`; the rewrite is configured only for `web`. The Aide image route handler becomes `force-static` with `generateStaticParams()` (or the images move to `public/`), and the build must show that the Aide page still renders `docs/guide.md`.
3. **Platform differences behind small adapters**, one per concern, each with a web implementation and a tablet implementation: file download and share (CSV exports, the HTML report), print to PDF (`window.print()` may not behave the same in a WebView, to investigate), the data-folder setup screen (skipped on tablet), file picking for imports (later).
4. **Responsive pass, landscape only.** Make the existing pages work at tablet landscape widths and with touch (hit targets, hover-only affordances, the keyboard shortcuts of « À classer » that a tablet has no keys for). This is real design work, not plumbing, and it is shared code. The widths are to be confirmed on the iPad Pro 11-inch (2nd generation); a landscape iPad is wider than the `max-w-5xl` Nav, so the Nav is not the first problem.
5. **No second UI.** If a screen cannot reasonably work on a tablet, it is hidden on that target (for example the printable report) and listed as a known gap, not rewritten.

## 7. Spikes (each ends with a go or no-go written in the tracker)

1. **Seam and static export, on desktop.** Introduce the transport seam and build a static export that still works against the dev backend over `fetch`. Proves the frontend side with no tablet involved. Success: every page loads from the static files and `npm test`/lint/build stay green; the web target is byte-for-byte the same behaviour.
2. **Backend in Pyodide, in a desktop browser.** Run `backend/app` in a Web Worker: load `pydantic`, `fastapi`, `sqlite3`; initialise the schema; run one recompute and the dashboard payload on the demo data; compare the JSON with the real backend's for the same data. Measure cold start, memory and the time of `recompute_all`. Success: identical payloads, start under about 10 s on the iPad class of hardware (to be measured on the iPad itself in spike 4), and a way to run the existing pytest suite against it or a documented reason it cannot.
3. **Persistence.** Save and restore the database as a native-style file (simulated by a Blob download/upload on desktop first). Success: kill and reopen with no data loss, and an interrupted write leaves the previous file intact.
4. **iPad test, without a Mac.** Two paths, to try in this order.
   - Path 1, web app on the home screen. Host the static export over HTTPS (the files hold no private data), open it in Safari on the iPad, "Add to Home Screen". Needs no Apple account and no Mac. Questions to answer: does Pyodide run, where the database file lives (the origin-private file system, or a file picked from the Files app), and whether the data survives a force close, a reboot and a week without opening it. Home-screen web apps are exempt from Safari's 7-day storage cap according to WebKit ([Updates to Storage Policy](https://webkit.org/?p=14403)), but reports disagree on details and nothing is proven for our case. HTTPS being required for a service worker on a LAN address is not verified here.
   - Path 2, Capacitor shell. EXCLUDED on 2026-11-21: it needs an Apple signature, and the owner refuses any Apple service. Kept here only to explain why. Needs a macOS build (Xcode only runs on macOS), for example a cloud macOS runner, then an install on the iPad through a signing tool such as Sideloadly from Windows with the iPad's own free Apple ID. A free Apple ID installs for 7 days and then the app must be refreshed, with a cap of 3 sideloaded apps ([Sideloadly FAQ](https://sideloadly.io/faq)); whether Sideloadly accepts an IPA built on a cloud runner is not verified. iOS cannot run an unsigned executable: every app must be signed.
   Success: the app opens offline on the iPad, shows the demo data, then the copied `compta.db`, and survives a force close and a reboot.
5. **Android.** The same installable web app, opened in Chrome on an emulator (Android Studio runs on Windows) or a tablet; a native shell is only worth it if the web app falls short. Deferred.

## 8. Out of scope for now

Importing statements on the tablet, syncing or merging data between the PC and the tablet, printable PDF report on the tablet, App Store and Play Store publication, encryption of the database at rest (to be decided before any store release, since this is private financial data).

## 9. Constraints that follow from the project's rules

- Desktop behaviour and tests do not change; the pytest and vitest suites stay green on every step.
- No migration code and no compatibility code for old databases (project rule): the tablet database is always created by the same `init_db`.
- Never put private data in the repository: the tablet build ships only the empty schema and, for tests, the fictional `data/demo` statements.
- The frozen import hash and everything that feeds it must give identical results on the tablet (same Python code, which is another argument for B).
- User-facing text stays French; docs stay English; the user guide (`docs/guide.md`) is updated in the commit that ships a user-visible change.

## 10. Open questions for the owner

The remaining open questions sit in the backlog items that need them (`tablet-load-database`, `tablet-data-protection`, `tablet-hosting`). The list of items is in `backlog/feat/tablet-port.md`.
