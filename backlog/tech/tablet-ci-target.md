# Tablet: keep the tablet target built and tested in CI

## Context

The frontend has a second build target (`NEXT_PUBLIC_COMPTA_TARGET=tablet`, `npm run build:tablet --prefix frontend`) and the backend runs in the browser (`tablet/`). A regression on either goes unnoticed on the desktop. CI (`.github/workflows/ci.yml`, ubuntu) runs: backend `ruff check .`, `ruff format --check .` and `pytest` from `backend/` on Python 3.11 and 3.14; frontend (Node 24 since 2026-12-05, Node 22 failed `npm ci` on the npm 11 lockfile) `npm ci`, lint, vitest and `npm run build`. Not covered today: `tablet/` (its Python `bridge.py` is outside `backend/`, so ruff skips it), the tablet build, the browser check, and the library versions Pyodide ships. Changing CI needs the owner's explicit approval. Umbrella: `backlog/feat/tablet-port.md`.

Facts for the steps below:

- Pyodide 314.0.8 ships FastAPI 0.136.1, pydantic 2.12.5 (`pydantic_core` 2.41.5), Starlette 1.0.0 and httpx 0.28.1, older than the pins of `backend/requirements.txt` (FastAPI 0.164.0). The unchanged suite passes on them (482 tests, 2026-11-22), run without a second venv: `pip install --target <dir> fastapi==0.136.1 pydantic==2.12.5 pydantic-core==2.41.5 starlette==1.0.0 httpx==0.28.1`, then `PYTHONPATH=<dir> python -m pytest`. That run was on CPython 3.12 (this machine has no 3.14); CI already has 3.14, the version Pyodide runs, so the job belongs there.
- `npm run build:tablet` needs the network: PyPI (python-multipart) and jsDelivr (the Pyodide wheels, cached in `tablet/dist/cache`, checked by sha256). A CI cache for that folder avoids repeating it.
- `tablet/check-in-browser.mjs` needs a Chromium-family browser (`COMPTA_EDGE` names it; the default is the Windows Edge path), Node with `node:sqlite` (unflagged from Node 22.13, Node 24 in CI, so available) and the demo database built by `reset_db.py` (see "Throwaway demo DB" in `.claude/CLAUDE.md`). It takes about 100 seconds and sometimes needs a retry of its own downloads (`tablet-cancelled-downloads`).

## To do / to investigate

- Read the first CI run after the push: the `pyodide` job (the suite on Python 3.14 with the Pyodide library versions, `ruff` on `tablet/`) and the tablet build in the `frontend` job (cache fill, then `check-no-private-data`, which has only been run on Windows paths) have not run on GitHub yet. Report the added time here.
- Keep CI green and no slower than needed; report the added time.

## Progress
- 2026-12-05: CI written in `.github/workflows/ci.yml`, run locally in pieces, not yet on GitHub. The `frontend` job runs `npm run build:tablet` after `npm run build`, with `tablet/dist/cache` cached by the hash of `tablet/build-assets.mjs` and `frontend/package-lock.json`. A new job `pyodide` (Python 3.14, the Python of Pyodide) runs `ruff check` and `ruff format --check` on `tablet/` with the backend config, installs FastAPI 0.136.1, pydantic 2.12.5, `pydantic-core` 2.41.5, Starlette 1.0.0 and httpx 0.28.1 with `pip install --target`, and runs `pytest` with that folder first on `PYTHONPATH`. Checked here on Windows (CPython 3.12): the same `ruff` commands pass (1 file), `pytest` with those versions passes (488 tests, FastAPI 0.136.1 confirmed loaded), the `cp314` wheel of `pydantic-core` 2.41.5 exists for Linux, the workflow parses as YAML, `npm run build:tablet` passes. The headless-browser check stays manual, before a merge (owner's decision, 2026-12-05).
