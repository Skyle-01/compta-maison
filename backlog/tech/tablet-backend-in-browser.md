# Tablet: run the backend logic in the browser

## Context

On the tablet there is no server: the backend logic has to run inside the page, in a Web Worker. The option is chosen by `tablet-technology-research` (provisional candidate: Pyodide, the existing Python in WebAssembly). The money logic must stay identical to the desktop one, including the frozen import hash (`TestDefaultFormatFrozen` in `backend/tests/test_parsing.py`). Depends on `tablet-technology-research` and `tablet-transport-seam`. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- Run the chosen backend in a Web Worker on a desktop browser, behind the transport seam. For Pyodide: load `pydantic`, `fastapi` (not confirmed under Pyodide) and `sqlite3`, register the `casefold` SQL function, call the app in-process with no HTTP server, or call the route functions directly if FastAPI does not load.
- Parity: for the demo data (`data/demo`), every GET route the pages use returns the same JSON as the real backend (dashboard, averages, transactions, categories, rules, accounts). Write the comparison as a script.
- Run the existing pytest suite against it, or write down why it cannot run.
- Measure on the iPad Pro 2020: cold start, warm start, memory, the time of `recompute_all`. The bar is a cold start under 10 seconds (owner).
- End with a written go or no-go.

## Progress
