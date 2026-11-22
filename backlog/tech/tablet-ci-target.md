# Tablet: keep the tablet target built and tested in CI

## Context

The frontend has a second build target (`NEXT_PUBLIC_COMPTA_TARGET=tablet`, `npm run build:tablet --prefix frontend`) and the backend runs in the browser (`tablet/`). A regression on either goes unnoticed on the desktop. CI (`.github/workflows/ci.yml`, ubuntu) runs: backend `ruff check .`, `ruff format --check .` and `pytest` from `backend/` on Python 3.11 and 3.14; frontend (Node 22) `npm ci`, lint, vitest and `npm run build`. Not covered today: `tablet/` (its Python `bridge.py` is outside `backend/`, so ruff skips it), the tablet build, the browser check, and the library versions Pyodide ships. Changing CI needs the owner's explicit approval. Umbrella: `backlog/feat/tablet-port.md`.

Facts for the steps below:

- Pyodide 314.0.8 ships FastAPI 0.136.1, pydantic 2.12.5 (`pydantic_core` 2.41.5), Starlette 1.0.0 and httpx 0.28.1, older than the pins of `backend/requirements.txt` (FastAPI 0.164.0). The unchanged suite passes on them (482 tests, 2026-11-22), run without a second venv: `pip install --target <dir> fastapi==0.136.1 pydantic==2.12.5 pydantic-core==2.41.5 starlette==1.0.0 httpx==0.28.1`, then `PYTHONPATH=<dir> python -m pytest`. That run was on CPython 3.12 (this machine has no 3.14); CI already has 3.14, the version Pyodide runs, so the job belongs there.
- `npm run build:tablet` needs the network: PyPI (python-multipart) and jsDelivr (the Pyodide wheels, cached in `tablet/dist/cache`, checked by sha256). A CI cache for that folder avoids repeating it.
- `tablet/check-in-browser.mjs` needs a Chromium-family browser (`COMPTA_EDGE` names it; the default is the Windows Edge path), Node with `node:sqlite` (unflagged from Node 22.13, to check against the CI's `node-version: 22`) and the demo database built by `reset_db.py` (see "Throwaway demo DB" in `.claude/CLAUDE.md`). It takes about 100 seconds and sometimes needs a retry of its own downloads (`tablet-cancelled-downloads`).

## To do / to investigate

- Add the tablet build to the frontend job (`npm run build:tablet`), with the cache of `tablet/dist/cache`.
- Add `ruff check` and `ruff format --check` on `tablet/` (`tablet/` has no ruff config of its own, so pass `--config backend/pyproject.toml`, for `tablet/` only: with that option ruff sorts the imports of `backend/` differently and flags files that CI accepts).
- Add a backend job that runs the suite on the Pyodide library versions (the method above) on Python 3.14.
- Decide with the owner whether the headless-browser check runs in CI (it needs the demo database, a browser and the built export) or stays a manual check before a merge.
- Keep CI green and no slower than needed; report the added time.

## Progress
