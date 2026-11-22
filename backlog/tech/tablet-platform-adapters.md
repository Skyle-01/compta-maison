# Tablet: adapters for what a browser app does differently

## Context

Some desktop features assume a normal browser tab or a data folder. On the tablet each one needs a second implementation behind a small adapter, so that pages stay free of `if (tablet)` (the one build flag is `frontend/src/lib/tablet/target.ts::IS_TABLET`, used by `api.ts` for the transport, by the database gate in `layout.tsx` and by Réglages). Umbrella: `backlog/feat/tablet-port.md`.

Done on desktop Edge: the Aide images (the route `frontend/src/app/aide/img/[name]/route.ts` is `force-static` and the images are copied into the export; this also means the web build now reads them at build time); the data folder gate needs no adapter (`GET /api/data-dir` answers "configured" with no path, and `DataDirGate` makes no other call); file picking is a plain `<input type="file">` (`components/DatabaseLoader.tsx`).

Still to do: one use of `/api/` bypasses the single request path: the CSV export link `transactionsExportUrl` in `frontend/src/lib/api.ts` is an `<a href>` that goes to the network, which a tablet without a server cannot serve. The other candidates are the configuration and statement exports of Réglages (they write into a data folder), the HTML report of `lib/mobileReport.ts` (a Blob download), and print to PDF (`window.print()` for `/rapport`).

## To do / to investigate

- One adapter per concern, each with a web implementation (unchanged) and a tablet one: download and share (the CSV link and the Blob downloads), print, and the exports that write into a data folder.
- Downloads and print are the item `tablet-report-and-exports`; do them there, not here. This item is the shared mechanism they use.
- Check on the iPad what the home-screen web app really allows (Blob downloads, the share sheet, `window.print()`, the file picker); do not assume it from Safari or from Edge.

## Progress
