# Tablet: one transport seam in the frontend and a static export

## Context

All frontend traffic goes through one `fetch(path, init)` call, in `request()` of `frontend/src/lib/api.ts`. `/api/*` reaches the backend through a Next rewrite in `frontend/next.config.ts`, which a static export does not support. The only route handler is `frontend/src/app/aide/img/[name]/route.ts` (a static export needs it `force-static` with `generateStaticParams()`, see `frontend/node_modules/next/dist/docs/01-app/02-guides/static-exports.md`). The Aide page (`frontend/src/app/aide/page.tsx`) is the one server component: it reads `docs/guide.md` through `node:fs` with a path relative to `process.cwd()`, which a static export runs once at build time. This item does not depend on the technology research: the seam is the same whatever runs behind it. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- `request()` calls a `transport(path, init)` function. The web target keeps `fetch`, with no change in behaviour.
- Find every use of `/api/` that bypasses `request()`: `grep -rn "/api/" frontend/src`. Known candidates: `transactionsExportUrl`, the config and statement exports, the multipart upload of the Import page, the Aide images. Each goes behind the seam or behind a platform adapter (`tablet-platform-adapters`).
- A build-time target setting (`web` or `tablet`); `output: "export"` and the rewrite are chosen by it. No `if (tablet)` in pages.
- Check: the web target is unchanged (`npm run lint`, `npm test`, `npm run build` green, and a manual pass on the dev server on a port other than 8000 and 5174); the tablet target builds a static export whose pages open and call the dev backend through the seam.

## Progress

- 2026-11-21 (branch `feat/tablet-port`): done. `request()` calls `transport`, `setTransport` swaps it (vitest covers both paths); `NEXT_PUBLIC_COMPTA_TARGET=tablet` (`npm run build:tablet`, `frontend/scripts/build-tablet.mjs`) gives `output: "export"` and no rewrite; the Aide image route is `force-static` with `generateStaticParams` (images are now read at build time on the web target too). Only one `fetch` exists; the one `/api/` use outside `request()` is the `<a href>` of `transactionsExportUrl` (a download, left to `tablet-platform-adapters`). Checked: lint, vitest (192), web build and tablet build exit 0; the export, served with `/api` forwarded to a demo backend on port 8100, answers 200 on `/`, `/budget`, `/aide`, an Aide image and the API. Not done: pages rendered in a browser, and a manual pass of the web target on the dev server.
