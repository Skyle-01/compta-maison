# Tablet: research the technologies for one shared codebase

## Context

The technology stack for the tablet port is deliberately open (owner, 2026-11-21). The target is a home-screen web app on an iPad Pro 11-inch 2nd generation (iPadOS 27.0.1), with Android later, one shared codebase, the database on the tablet, nothing through Apple's services. The constraints are in `docs/tablet-port/spec.md` section 2 and the candidate table in section 5. This research decides the backend side (where the Python logic runs, or what replaces it) and checks the frontend side (static export, offline, installable). Umbrella tracker: `backlog/feat/tablet-port.md`.

## To do / to investigate

- Compare at least: Pyodide (the current Python backend in the browser), a backend rewritten in Rust or another compiled language and run as WebAssembly, SQLite compiled to WebAssembly with a TypeScript rewrite of the backend. The remote backend is rejected and listed only for completeness.
- For each option, write down: code forks avoided, cold start and memory on the iPad Pro 2020 (about 6 GB, to check), how a real database file is kept in the browser's storage, how the `casefold` SQL function is reproduced, whether the 5.9k lines of pytest can run against it, effort in days.
- Check what holds on iPadOS 27 and its WebKit: WebAssembly limits, storage persistence and eviction for home-screen web apps, the origin-private file system. The facts in the spec come from older versions.
- Check the frontend side: static export of Next 16 with these pages, service worker offline caching, installability on iOS and Android.
- Output: update spec section 5 with a recommendation, the facts and what is not proven; adjust the spike items (`tablet-backend-in-browser`, `tablet-database-persistence`) to the chosen option.

## Progress
