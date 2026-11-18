# Category and transaction routes call apply_rules in a connection separate from their write

## Context

`apply_rules(db_path)` (`core/categorize.py`) opens its own connection. Several routes write in one `with connect(db_path)` block, close it (commit), then call `apply_rules(db_path)`: so the write and the re-derivation are two transactions, and a failure or crash between them leaves the write committed with stale rule results. `recompute_all` and the rule routes (`api/rules.py::_refresh`) already run their steps in one transaction through the `<name>_in(conn)` functions (`apply_rules_in`).

Call sites:

- `api/categories.py::create_category` (after the migration of rules and transactions into the new child, only when `moved`)
- `api/categories.py::move_to_category` (when rules moved)
- `api/categories.py::delete_category` (always, after the DELETE)
- `api/transactions.py` bulk PATCH (when `category_id` is null)
- `api/transactions.py::patch_transaction` (cleared override; the later read opens a third connection)

## To do / to investigate

- Replace each `apply_rules(db_path)` with `apply_rules_in(conn)` inside the existing `with connect(...)` block, so the write and the re-derivation commit or roll back together.
- Check that none of these blocks relies on the commit happening before `apply_rules` (for example the `rowcount` checks, or reading the result after the block).
- Add a test that forces `apply_rules_in` to raise and checks the write was rolled back, for at least one route.
- Keep the behaviour otherwise unchanged (same responses, same status codes).

## Progress

- 2026-11-18: found during the review of 2026-11-18; not fixed. Line numbers drift, search for `apply_rules(` in both routers.
