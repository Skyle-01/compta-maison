# Tablet: run the backend logic in the browser

## Context

On the tablet there is no server: the backend logic has to run inside the page, in a Web Worker. The research (`docs/tablet-port/spec.md` section 5, 2026-11-21) recommends Pyodide, the existing Python in WebAssembly, with the fall-back of a TypeScript rewrite on SQLite WebAssembly if the iPad test fails. The money logic must stay identical to the desktop one, including the frozen import hash (`TestDefaultFormatFrozen` in `backend/tests/test_parsing.py`). Depends on `tablet-transport-seam`. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- Run `backend/app` in a Web Worker on a desktop browser, behind the transport seam, with the Pyodide 314 line (CPython 3.14.2). Pin Pyodide 314.0.8 (the spec's sizes were measured on 314.0.2; same package versions in both) and self-host its files (no CDN at run time, the app must open offline).
- Packages: `pydantic` (2.12.5), `pydantic_core` (WebAssembly wheel) and `fastapi` (0.136.1) come from the Pyodide distribution, `sqlite3` is bundled. `python-multipart` is not in the distribution and FastAPI refuses to import the `imports` router without it: ship its pure-Python wheel. The desktop venv has newer pydantic, FastAPI and Starlette than Pyodide: record the versions that run on the tablet and check the API behaves the same.
- In-process call: build an ASGI scope in the Worker, call the FastAPI app, return status, headers and body to the transport. No uvicorn, no socket. Drive the ASGI lifespan so `init_db` runs, and call `create_app` with a path in the in-memory file system (`GET /api/data-dir` then says "configured": check that `DataDirGate` makes no other call).
- Before `create_app`, check that the database file exists in OPFS; if not, show the French "load a database" screen (`init_db` would create an empty database). The database copy and the static build come from the same commit.
- Read-only: the tablet transport answers every non-GET request with a French error (the pages print it through `errorMessage`), lifted by `feat/tablet-edit`.
- Version gap: run the unchanged desktop suite on CPython 3.14 in a second venv with Pyodide's versions (FastAPI 0.136.1, Starlette 1.0.0, pydantic 2.12.5). This covers the French validation messages. Adding it to CI is `tablet-ci-target` and needs the owner's agreement.
- Thread pool: all 33 routes are plain `def`, so FastAPI sends them to anyio's thread pool, which cannot start in Pyodide ("can't start new thread"). Run the thread-pool work inline in a tablet-only shim; no change in `backend/app`, desktop untouched.
- `casefold`: nothing to reproduce, it is the same CPython `str.casefold`, in the Python logic (`core/transfers.py`) and in the SQL function registered by `db.connect()`. Check the demo data's deposit match gives the same result.
- Parity: for the demo data (`data/demo`), every GET route the pages use returns the same JSON as the real backend (dashboard, averages, transactions, categories, rules, accounts). Write the comparison as a script.
- Tests: `TestClient` starts a blocking-portal thread, so the suite cannot run unchanged inside Pyodide. Run the tests that do not use the `client` fixture (about 2.6k of the 5.9k lines) in Pyodide under Node with pytest; for the tests that use it (about 3.1k lines: the `test_api_*` files and seven others, listed in the spec section 5.2) write a `TestClient` replacement on the in-process bridge, or write down why not. Check also `sqlite3.sqlite_version` in Pyodide.
- Measure on the iPad Pro 2020, starting with a throwaway page that loads Pyodide, the wheels and `app.main` and prints the timings (hosting over HTTPS belongs to `tablet-hosting`, not changed here): cold start after a fresh install, cold start after a force close, warm start, memory and responsiveness of « Le mois » and « À classer », the time of `recompute_all`. The bar is a cold start under 10 seconds (owner). If it fails, first cut what Pyodide loads at start.
- Go or no-go for the stack: cold start under 10 s, ten minutes of use on the demo data without a system reload, identical JSON to the desktop backend, and the database file surviving a force close and a reboot (with `tablet-database-persistence`). On no-go, write it down and take the fall-back to the owner: a TypeScript backend on the official SQLite WebAssembly build is a full fork of about 5.2k lines plus the tests, so it is the owner's decision.

## Progress

- 2026-11-21: research done, Pyodide chosen as the candidate (spec section 5). Facts found: FastAPI and `pydantic_core` are in the Pyodide 314.0.2 and 314.0.8 distributions; nothing runs on the iPad yet.
