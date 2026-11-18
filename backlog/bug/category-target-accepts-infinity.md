# PUT /api/categories/{id}/target answers 500 on an infinite or huge amount

## Context

`CategoryTargetIn.budget_target` (`schemas.py`) is `float | None` with `gt=0` only. Pydantic's default `allow_inf_nan` lets `Infinity` through (Starlette's JSON parser accepts the `Infinity` token, and `1e999` parses to infinity). `set_category_target` (`api/categories.py`) then calls `db.to_cents`, which does `int(round(amount * 100))`: `int(inf)` raises `OverflowError`, and a very large finite value (`1e300`) gives an integer too big for SQLite. Both end as an unhandled 500 « Internal Server Error » instead of a French 422.

## To do / to investigate

- Reproduced 2026-11-18 on a fresh DB (TestClient, one category): bodies `{"budget_target": Infinity}`, `{"budget_target": 1e999}` and `{"budget_target": 1e300}` all return 500.
- Reject non-finite and absurdly large amounts with a French 422 (for example `allow_inf_nan=False` plus an upper bound on the field, or a check before `to_cents`). The import already rejects non-finite numbers (`parsing.py`, `math.isfinite`, commit ae4bd1d); keep one rule for both places.
- Check the other euro inputs that go through `to_cents` (the split amount of `PATCH /api/transactions/{id}`, the manual transfer pair) for the same gap.
- Add a test next to the existing target tests in `backend/tests/test_api_categories.py`, asserting the French message.

## Progress

- 2026-11-18: found during the review of 2026-11-18, reproduced the same day; not fixed.
