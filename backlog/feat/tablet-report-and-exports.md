# Tablet: report and exports

## Context

The Export page offers a printable PDF report at `/rapport` (`window.print()`), a self-contained HTML page for a phone (`lib/mobileReport.ts`, saved as a Blob), CSV exports of transactions, and the configuration and statement exports of Réglages. In a home-screen web app, printing and downloading may not behave as in a browser tab, and none of it is verified on iPadOS 27. Owner decision, 2026-12-06: the Export and Import pages stay greyed out on the tablet (the reports are what one sends to a tablet or a phone, so they are useless on it; import never comes to the tablet), which leaves only what the tablet itself would hand out (the database export of `tablet-database-backup`). Depends on `tablet-platform-adapters`. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- Test on the iPad what `window.print()`, a Blob download and the Web Share API (`navigator.share`, with files) do in the installed app.
- For each export decide: works as is, works through an adapter (share sheet), or is hidden on the tablet and listed as a known gap in the guide.
- The configuration and statement exports write into a data folder that does not exist on the tablet: they need another destination or are hidden.
- User-visible: update `docs/guide.md` for what is hidden or changed.

## Progress
