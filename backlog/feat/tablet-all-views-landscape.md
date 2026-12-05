# Tablet: every page usable in landscape and read-only

## Context

First real use (owner): consult every view, which is what the app is for. Same features as the web app in the end, starting read-only. Landscape only. The UI is desktop-only today, checked at about 1400 px; an iPad Pro 11-inch 2nd generation is about 1194 x 834 CSS px in landscape (from memory, to check on the device). The 12 pages are listed in `frontend/src/app` and described in `.claude/rules/frontend-pages.md`. Depends on the tablet build (`npm run build:tablet`, done). Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- A read-only setting of the tablet target. Write actions are hidden or disabled in the UI, and the in-browser backend refuses writes, so a bug in the UI cannot change the database. Define the list of write actions from the routes that are not GET.
- Go through the 12 pages at 1194 x 834: nothing cut off, the Nav fits on one line, tap targets large enough, no feature that works only on hover or with a keyboard shortcut for reading.
- Pages that are mostly for editing (« À classer », Catégories, Règles, Réglages, Import) must open and show their data, with the write controls off, not disappear.
- Check each page on the iPad (`tablet-device-test`) with the demo data.
- Desktop behaviour unchanged: vitest, lint and build green. A new vitest file for any new pure helper, per project rule.

## Progress
- 2026-11-22: all 11 pages open with data at 1194 x 834 in headless Edge (`tablet/check-in-browser.mjs`), the Nav and every page render without an error message. Not done: the layout itself has not been looked at (nothing cut off, tap targets, the Nav on one line), no write control is hidden yet (the transport only answers a non-GET with a French refusal, so a button that writes shows that message), and nothing was seen on the iPad.
- 2026-12-06: owner decision: Import and Export are greyed out, not hidden. In the tablet build the Nav shows them as grey, not clickable entries with the tooltip "Indisponible sur la tablette (lecture seule)" (`lib/nav.ts::TABLET_GREYED`, `components/Nav.tsx`); their URLs still open. Lint, vitest and build pass on desktop; not looked at in the tablet build or on the iPad. Not done: the write controls of the other editing pages (À classer, Catégories, Règles, Réglages) are still shown and meet the 405.
