# Tablet: test protocol on the iPad

## Context

The only way to know what the iPad does is to test on it: iPad Pro 11-inch 2nd generation, iPadOS 27.0.1. Several facts in the spec are not confirmed on this system (storage persistence, WebAssembly speed and memory, home-screen web apps). This item is the written checklist and its results, used by the spikes that need the device. There is no Mac, so no Web Inspector: every number must be read on the screen, through `tablet-diagnostics-page`. The desktop equivalent of most steps is `tablet/check-in-browser.mjs` (headless Edge), which says nothing about WebKit. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- Prerequisites: a host over HTTPS (`tablet-hosting`) and the diagnostics page (`tablet-diagnostics-page`). Until both exist, nothing here can start.
- Install: open the hosted app in Safari, add it to the home screen, open it from the icon: full screen, no Safari bar, landscape. (The manifest comes with `tablet-installable-app`: until then, test in a Safari tab and say so.)
- Load a database: from the loading screen, with the file from the PC; first with the demo database. Check the file picker of iPadOS gives the file (Files app), and which route brings the file to the iPad (`tablet-load-database`).
- Offline: airplane mode, force close, open again: the app and its database are there (needs the service worker of `tablet-installable-app`).
- Survival: force close, reboot, a week without opening: the database is intact (`tablet-database-persistence`).
- Measure, read on the diagnostics page: cold start after a fresh install and after a force close (the bar is 10 seconds, owner), warm start, `retries` over many reloads (`tablet-cancelled-downloads`), memory and responsiveness of « Le mois » and « À classer ».
- Use the fictional demo data only, until `tablet-data-protection` is done and the owner agrees to copy the real database.
- Record every result with the date and the iPadOS version under Progress, with what was not tested.
- The go or no-go for the stack is decided from these results (`tablet-backend-in-browser`); on a no-go, the owner decides the fall-back.

## Progress
