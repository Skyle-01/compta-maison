# Tablet: adapters for what a browser app does differently

## Context

Some desktop features assume a normal browser tab or a data folder. On the tablet each one needs a second implementation behind a small adapter, so that pages stay free of `if (tablet)`. Candidates found in the code: the data folder setup screen (`frontend/src/components/DataDirGate.tsx`, the tablet has no folder to choose), file downloads by URL or Blob (CSV exports, the HTML report of `lib/mobileReport.ts`), print to PDF (`window.print()` for `/rapport`), the Import page's file upload, the Aide images route. Depends on `tablet-transport-seam`. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- One adapter per concern, each with a web implementation (unchanged) and a tablet one: data folder gate, download and share, print, file picking.
- For the first version (read-only views), only the Aide images are needed: the data folder gate needs no adapter, because `GET /api/data-dir` answers "configured" when the app is created with a database path (spec section 5.5; check `DataDirGate` makes no other call). The rest is listed so that nothing is forgotten: downloads and print are the item `tablet-report-and-exports`, file picking is `tablet-load-database`.
- Check on the iPad what the home-screen web app really allows (Blob downloads, the share sheet, `window.print()`); do not assume it from Safari.

## Progress
