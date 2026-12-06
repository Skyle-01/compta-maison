# Tablet: edit from the tablet like the web app does

## Context

The end goal is the same features as the web app (owner: "no more, no less"), starting read-only (lifted on 2026-12-06, see Progress). Editing means classing in « À classer », editing categories, rules, targets and accounts, transfers. « À classer » has keyboard shortcuts (arrows, Enter, Alt+M, Alt+Z) that a tablet without a keyboard cannot use; see `.claude/rules/frontend-pages.md`. The tablet and the PC databases diverge once the tablet is edited, so this item needs a decision on sync. Later item. Depends on `tablet-all-views-landscape`, `tablet-database-backup`, and a decision under `tablet-sync-and-import`. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- Test each write action on the iPad (the read-only rule is lifted for every route).
- Touch equivalents for every action that exists only as a keyboard shortcut or on hover, without a separate UI for the tablet.
- Check that rules, rule conflicts, the import hash and the recompute behave the same as on the desktop on the same data (parity script of `tablet-backend-in-browser`, extended to write routes).
- Decide the behaviour when the tablet and PC data diverge, with the owner.

## Progress
- 2026-12-06: owner direction: the tablet must be editable like the app on the PC, the only limit being how the data moves (no import on the tablet, ever; another mechanism is to be imagined; the reports of Export are for reading on a tablet or phone, so Export stays greyed too). Step (a) done: writes work end to end on desktop Edge. `workerTransport.ts` sends any method with a text body; `bridge.request` replaces `bridge.get`; `worker.mjs` runs the requests one at a time and, after a write with a status under 400, stores `/data/compta.db` in OPFS (`saveDatabase`, the same name-then-pointer switch) before it answers (a failed save is a French 500 asking to reload); the two « Sauvegarde » buttons of Réglages are disabled on the tablet (they write the Worker memory folders). `tablet/check-in-browser.mjs` creates a category through a fresh Worker, reads it back with another fresh Worker, checks it after a forced close of the browser and deletes it (44 checks pass). Not done: (b) « Exporter la base » from the tablet, with the spec section 2 line "no function gives the file back" rewritten (until then the guide and `remaining-tests.md` tell the owner not to edit the real copy on the iPad); (c) touch equivalents of the « À classer » shortcuts; a write on the iPad (nothing tried on it); the time of a write on a real database (the whole file is stored again each time; unmeasured); parity of write routes with the PC beyond this one create/delete (the `tablet-backend-in-browser` script). Statement import and the PC-tablet sync stay in `tablet-sync-and-import` (the owner chose a full replace of the PC database by the exported one, no merge).
