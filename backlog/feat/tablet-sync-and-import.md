# Tablet: sync with the PC and statement import

## Context

Out of this port's first versions (owner): statement import and syncing between the PC and the tablet. The copy of `compta.db` (`tablet-load-database`) started one-way with the PC as the reference; the tablet is editable since 2026-12-06 (see Progress). Import on the PC already works (`backend/app/core/inputs.py`, the Import page); on the tablet the `inputs/` folder does not exist. A sync has to cope with manual overrides (`category_manual`, `kind_manual`, notes), which survive a rebuild only through `overrides.csv` (`.claude/rules/config-files.md`). This item holds the questions for later and is nothing more. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- Decide whether import on the tablet is wanted at all, or only on the PC followed by a new copy.
- If edits on the tablet must come back to the PC: one-way merge of manual decisions through the existing overrides format, or a full replace with a warning. No design yet.
- Decide the transfer route without an Apple service (see `tablet-load-database`).

## Progress
- 2026-12-06: owner decisions. Import on the tablet will never exist (the `inputs/` folder is not coming there; another mechanism has to be imagined, not designed yet). Edits made on the tablet come back to the PC as a full replace of `compta.db` by the file exported from the tablet, with a warning, no merge. The tablet is editable since 2026-12-06 (see `tablet-edit`), so the copy is no longer one-way in effect: the two databases diverge and the last exported copy wins.
