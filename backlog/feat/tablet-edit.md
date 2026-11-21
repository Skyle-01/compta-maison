# Tablet: edit from the tablet like the web app does

## Context

The end goal is the same features as the web app (owner: "no more, no less"), starting read-only. Editing means classing in « À classer », editing categories, rules, targets and accounts, transfers. « À classer » has keyboard shortcuts (arrows, Enter, Alt+M, Alt+Z) that a tablet without a keyboard cannot use; see `.claude/rules/frontend-pages.md`. The tablet and the PC databases diverge once the tablet is edited, so this item needs a decision on sync. Later item. Depends on `tablet-all-views-landscape`, `tablet-database-backup`, and a decision under `tablet-sync-and-import`. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- Turn the read-only setting off page by page, with the matching backend routes, and test each write action on the iPad.
- Touch equivalents for every action that exists only as a keyboard shortcut or on hover, without a separate UI for the tablet.
- Check that rules, rule conflicts, the import hash and the recompute behave the same as on the desktop on the same data (parity script of `tablet-backend-in-browser`, extended to write routes).
- Decide the behaviour when the tablet and PC data diverge, with the owner.

## Progress
