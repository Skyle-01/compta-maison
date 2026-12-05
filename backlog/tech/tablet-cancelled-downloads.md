# Tablet: Chromium cancels downloads of the Worker after a reload

## Context

In headless Edge (Chromium), a reload of the tablet app often ends with the Worker's downloads cancelled (about 1 reload in 10 on a bare probe page, 12 runs out of 20 in the full check): the browser reports `net::ERR_ABORTED`, cancelled by the client, while the static server saw no aborted request and no error. It hits whatever download is in flight about two seconds after the Worker starts: the 13 package downloads of Pyodide at once, or a single backend file. The cause of the cancellation is not known. WebKit (the engine of the iPad) may or may not do it. The app lives with it today: `tablet/worker.mjs` (`withRetries`) tries every download again, up to 4 times, with a pause of 0.25 s, 0.5 s and 1 s, and puts `retries` in the start-up timings. Tries made at once do not help (3 tries of one file were cancelled in the same millisecond), the pause does. Umbrella: `backlog/feat/tablet-port.md`.

How it was found, so that it can be redone (the probe scripts were throwaway and are not in the repository):

- Without the app, a page that starts a module Worker which fetches the 13 wheels of `out/tablet/pyodide/` with their `integrity` hashes never failed in 80 runs (with or without Pyodide loaded first).
- The same page reloaded at the same address (`Page.navigate` to the current URL over the DevTools protocol) failed in 2 runs out of 40, all 13 downloads at once.
- Ruled out by experiment: the integrity check (`checkIntegrity: false` still failed), a settle delay after Edge starts (6 s), a pause between two navigations (3 s), the test server, and Pyodide's own code (it aborts nothing for these downloads).
- The full check `tablet/check-in-browser.mjs` prints a timeline and the failed Worker requests when something fails (`COMPTA_VERBOSE=1` always).

## To do / to investigate

- Find out whether it happens on the iPad: reload the installed app many times and read `retries` (needs the on-screen readout of `tablet-diagnostics-page`: there is no Mac, so no Web Inspector).
- Find the mechanism if it matters: a real reload (F5, pull to refresh) instead of a navigation to the same address, another Edge or Chrome version, a Worker created while the previous document is still unloading. Do not spend time on it if the retries are enough on the iPad.
- Done on 2026-12-05: the service worker of `tablet-installable-app` fills its cache with the same retries (4 tries, 0.25, 0.5 and 1 s), file by file, not with `cache.addAll`. Not seen to retry yet in the desktop check; the iPad will tell.
- Delete this item when the iPad shows the retries are enough (or that the iPad does not do it), keeping one line about it in `tablet/worker.mjs` where it already is.

## Progress

- 2026-11-22: reproduced and worked around (see Context). Final loop of `tablet/check-in-browser.mjs` with the pause between tries: 20 runs, 0 failures, 12 runs needed at least one retry. That rate is much higher than the 1 reload in 10 seen on the probe page, so cancellations are common in the full check (each run reloads the page several times: after loading the database, after replacing it, at every page); every one was recovered after one retry (the logged `retries` was always 1). Earlier, with immediate retries and only the packages covered, 1 run in 9 still failed (a single file cancelled 3 times in the same millisecond), which is why the pause exists.
- 2026-12-05: on the iPad (iPadOS 27.0.1, WebKit) the four start-ups of the first run (Safari tab, installed app, after a force close, after a restart) all report 0 retries. Four starts are far from "many reloads": the question stays open, to read again over a series of reloads from the « Recharger » button.
- 2026-12-05 (evening): four more starts on the iPad in the offline run (reports E to H of `tablet-device-test`, one of them while the service worker filled its cache of 174 files, another after a restart): "Téléchargements relancés : 0" in all four, so 8 starts out of 8 without a retry. Still few: the item stays until a series of reloads is read. The service worker's own retries are not shown by the diagnostics page, so its cache fill cannot be said to have needed none (it did complete: 174 files, no error).
