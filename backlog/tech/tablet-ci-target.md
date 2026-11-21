# Tablet: keep the tablet target built and tested in CI

## Context

Once the frontend has a second build target (`tablet-transport-seam`) and the backend can run in the browser (`tablet-backend-in-browser`), a regression on either would go unnoticed on the desktop. CI today (`.github/workflows/ci.yml`) runs backend ruff and pytest on Python 3.11 and 3.14, and frontend `npm ci`, lint, vitest and build. Changing CI needs the owner's explicit approval. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- Add the tablet target build (static export) to the frontend job.
- If the backend runs in the browser on a Python version different from 3.11 and 3.14 (Pyodide ships its own), test that version too, or pin and document it.
- If the pytest suite can run against the browser backend, add it; otherwise keep the parity script of `tablet-backend-in-browser` as the check.
- Keep CI green and no slower than needed; report the added time.

## Progress
