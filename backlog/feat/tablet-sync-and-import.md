# Tablet: sync with the PC and statement import

## Context

Out of this port's first versions (owner): statement import and syncing between the PC and the tablet. The copy of `compta.db` (`tablet-load-database`) is one-way and the PC is the reference. Import on the PC already works (`backend/app/core/inputs.py`, the Import page); on the tablet the `inputs/` folder does not exist. A sync has to cope with manual overrides (`category_manual`, `kind_manual`, notes), which survive a rebuild only through `overrides.csv` (`.claude/rules/config-files.md`). This item holds the questions for later and is nothing more. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- Decide whether import on the tablet is wanted at all, or only on the PC followed by a new copy.
- If edits on the tablet must come back to the PC: one-way merge of manual decisions through the existing overrides format, or a full replace with a warning. No design yet.
- Decide the transfer route without an Apple service (see `tablet-load-database`).

## Progress
