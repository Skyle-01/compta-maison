# Suggest budget targets from the average spending

## Context

Budget targets (`categories.budget_target_cents`, set in Catégories with « ＋ objectif », `PUT /api/categories/{id}/target`) are typed by hand, one by one, and the owner does not know what value to give them: the current ones were not set well. The app already holds what a sensible default needs:

- `categorize.py::category_averages` (`GET /api/dashboard/averages?months=3|6|12|all&month=`): the average month per top-level category and per leaf over the last N complete budget months (the latest month and the partial ones are left out), spending side as `expenses`, plus each category's own `target`.
- `income_reference` (`api/dashboard.py`, `schemas.py`): the net average month of the `Revenus` group over the last 12 complete months, already used by `BudgetBalance` (margin = `income_reference` - Σ spending targets - savings goal).
- The monthly savings goal is a target on the top-level `Épargne` group (`SAVINGS_GROUP`), a floor, not a cap.
- Constraints of a target (`set_category_target`, `api/categories.py`): one per branch (a target under or above a targeted category is a 422), a leaf or a group, none in `Déficit` or below `Épargne`, none on a category whose last 12 complete months are net credit.

## To do / to investigate

Idea from the owner (2026-11-19), the spec is still to define: take the average spending of the complete months as the default target of each category, and offer a rule such as "save 10 % of the income, then spread the rest over the categories in proportion to their average spending, rounded down".

Open decisions for the spec (one round in the grilling format, with a recommended answer for each):

- Where it lives: a button on Catégories or Budget that proposes values, or a pre-filled field in the « ＋ objectif » form. A proposal the owner reviews, never an automatic overwrite of the targets already set.
- Which level gets the targets: leaves, top-level groups or both (the one-per-branch rule forces a choice per branch).
- The formula: savings share (10 % of `income_reference`, a parameter or a fixed value), how the remainder is shared (proportional to the average, or the average itself capped at the remainder), the rounding step (down to 5 or 10 euros), and what to do when the average spending already exceeds the income minus the savings.
- The window: 12 complete months like `income_reference`, or the 3/6/12 choice of the averages table.
- Existing targets: skip the categories that already have one, or show the proposal next to the current value and let the owner accept each.
- Pure helper in `lib/` (tested with vitest) or computed server-side; `lib/api.ts` and `docs/guide.md` move with it, and the « Budget » / « Catégories » screenshots if the UI changes.

## Progress

- 2026-11-19: item created at the end of a session; the existing pieces above were read, no code written.
