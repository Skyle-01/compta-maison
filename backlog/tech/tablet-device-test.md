# Tablet: test protocol on the iPad

## Context

The only way to know what the iPad does is to test on it: iPad Pro 11-inch 2nd generation, iPadOS 27.0.1. Several facts in the spec are not confirmed on this system (storage persistence, WebAssembly speed and memory, home-screen web apps). This item is the written checklist and its results, used by the spikes that need the device. There is no Mac, so no Web Inspector: every number must be read on the screen, through `tablet-diagnostics-page`. The desktop equivalent of most steps is `tablet/check-in-browser.mjs` (headless Edge), which says nothing about WebKit. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- Prerequisites: a host over HTTPS (`tablet-hosting`) and the diagnostics page (`tablet-diagnostics-page`). Until both exist, nothing here can start.
- First run, in a Safari tab: only what does not depend on storage (does Pyodide start, the start-up timings, the pages with the demo database). A Safari tab and the installed app do not share their storage (see the umbrella's working notes), so a tab says nothing about the database surviving or about `navigator.storage.persist()`.
- Install: open the hosted app in Safari, add it to the home screen, open it from the icon: full screen, no Safari bar, landscape. Every storage test below starts from the icon, and the diagnostics page says which of the two is running.
- Load a database: after the install, from the icon, on the loading screen, with the file from the PC; first with the demo database. Check the file picker of iPadOS gives the file (Files app), and which route brings the file to the iPad (`tablet-load-database`).
- Offline: airplane mode, force close, open again: the app and its database are there (needs the service worker of `tablet-installable-app`).
- Survival: force close, reboot, a week without opening: the database is intact (`tablet-database-persistence`).
- Measure, read on the diagnostics page: cold start after a fresh install and after a force close (the bar is 10 seconds, owner), the start when coming back to the app after some minutes and after some hours in another app (iPadOS may have discarded it, and then the whole start-up is paid again: how often is not known), warm start, `retries` over many reloads (`tablet-cancelled-downloads`), memory and responsiveness of « Le mois » and « À classer ».
- Use the fictional demo data only, until the owner agrees to copy the real database (minimum protection: `docs/tablet-port/spec.md` section 2). The owner agreed on 2026-12-05: the real database may be copied, following the minimum protection.
- Record every result with the date and the iPadOS version under Progress, with what was not tested.
- The go or no-go for the stack is decided from these results (`tablet-backend-in-browser`); on a no-go, the owner decides the fall-back.

## First run, step by step

Written on 2026-12-03, never run: every "expected" below is what should happen, not what was seen, and the names of the iPadOS screens may differ on iPadOS 27. The PC and the iPad are on the same home network, and the PC stays on with the server running during the whole run (there is no service worker yet). Commands are for Git Bash at the root of the repository; `$HOME/compta-tablette` is a folder outside the repository.

On the PC:

1. Build the export: `npm run build:tablet --prefix frontend`. Expected last line: `no private data in out ...`.
2. Build the demo database: `mkdir -p "$HOME/compta-tablette" && COMPTA_DB="$HOME/compta-tablette/demo.db" COMPTA_INPUTS_DIR=data/demo COMPTA_CONFIG_DIR=data .venv/Scripts/python backend/scripts/reset_db.py --source defaults`.
3. Find the PC's address on the home network (`ipconfig`, the IPv4 address of the adapter in use) and reserve it for the PC on the router, so it never changes. It is `<address>` below.
4. Make the certificates: `bash tablet/make-certificates.sh "$HOME/compta-tablette/tls" <address>`.
5. Start the server: `node tablet/serve.mjs "$HOME/compta-tablette/tls" --offer "$HOME/compta-tablette/demo.db"`. When Windows asks, allow Node on private networks. Leave it running.

On the iPad:

6. In Safari open `http://<address>:8444/racine.crt` and allow the download of the profile. In Settings, open the downloaded profile (shown at the top, or under General > VPN & Device Management) and install it. Then in Settings > General > About > Certificate Trust Settings switch on `compta-maison, racine locale`.
7. In Safari open `https://<address>:8443/`. Expected: no certificate warning, « Démarrage de l'application... » for some seconds, then « Charger la base de données ». A warning, a blank page or an error text: stop and write down what the screen shows.
8. Still in the Safari tab: open `https://<address>:8443/fichier/demo.db` and accept the download, go back to the app, choose that file (Files > Downloads) on the loading screen. Expected: the page reloads on « Le mois » with figures. Open each page of the navigation. Then Réglages > « Base de la tablette » > « Diagnostic de la tablette » > « Copier le rapport », and paste the report into a note: report A.
9. Install: Share button > Add to Home Screen. Open the app from its icon. Expected: full screen with no Safari bar, and the loading screen again (the installed app does not share the tab's storage). Choose `demo.db` again, then on the diagnostics page check « Ouverte depuis l'icône de l'écran d'accueil : oui », tap « Demander le stockage persistant », copy the report: report B.
10. Close the app by force (swipe it away in the app switcher), open it from the icon, copy the report (report C: its « Prêt après l'ouverture de la page » is the cold start, the bar is 10 s). Restart the iPad, open the app, copy the report (report D: the database must still be loaded).

To bring back: the four reports, and for any step that did not go as expected, what the screen showed.

## Progress

- 2026-12-05: first run of "First run, step by step" on the iPad Pro 11-inch 2nd generation, iPadOS 27.0.1 (Safari 27.0.1), demo database only. The server ran on another PC than the development one (no administrator rights on this one). Every step went as expected: the root certificate installed and trusted, `https://<address>:8443/` opened with no warning, `demo.db` loaded through the Files picker, every page showed, the app runs in landscape, the navigation fits on one line, nothing is cut or too small for a finger. The owner's own notes: persistent storage granted (step 9), "10.1: 3 to 4 s" (read as the cold start after the force close timed by hand; report C says 6.6 s from the page opening, not reconciled: the page's own figure does not include the time iPadOS takes to launch the app, so a hand figure lower than it is odd).

  | Report | Case | Pyodide loaded | Backend ready | Ready after page opening | Persistent storage | Retries |
  | --- | --- | --- | --- | --- | --- | --- |
  | A | Safari tab, after loading the database | 3.1 s | 6.2 s | 6.4 s | no | 0 |
  | B | icon, first opening, after loading the database again and the button | 3.1 s | 6.2 s | 6.4 s | yes | 0 |
  | C | icon, after a force close | 3.1 s | 6.3 s | 6.6 s | yes | 0 |
  | D | icon, after a restart of the iPad | 5.9 s | 10.2 s | 21.6 s | yes | 0 |

  Against the bar of 10 s: fresh install and force close pass (6.4 and 6.6 s). The first opening after a restart does not (21.6 s). In D every Worker step is about 1.8 times slower than in C, and the page figure is 11.4 s above the backend figure (0.2 to 0.3 s in A to C); those 11 s are spent before the Worker starts, in loading the page or its scripts. Explanation from the owner: the app was opened as soon as the home screen showed, before the iPad had settled after the restart; not measured again. The owner's call: no time spent on these timings, the first run worked well (the 3 to 4 s of "10.1" was counted in the head, more like 5 to 6 s). The user agent also changed between C and D (`Macintosh; Intel Mac OS X` in A to C, `Mobile/15E148` in D): not explained, to watch. Database: the same file `compta-1796498907403.db` (128 KB) and the same pointer file in C and D, so it survived the force close and the restart. "Downloads relaunched" is 0 in the four reports.
  Next (service worker written the same day, see `tablet-installable-app`): the offline run, step by step with the expected results and the reports to bring back, is `docs/tablet-port/offline-test.md` (reports E, F and G, H optional).
  Not tested yet: offline (the service worker exists since the same day, not run on the iPad), coming back after some minutes and after some hours in another app, a week without opening, replacing the database from Réglages on the iPad, memory and responsiveness of « Le mois » and « À classer » beyond "it works", a second opening after a restart, many reloads for the retries.
- 2026-12-05 (evening): the offline run (`docs/tablet-port/offline-test.md`) on the same iPad, demo database; the service worker is in `tablet-installable-app`. Owner's words: nothing deviated from what was expected. Report H was taken about 5 minutes after G (22:21 against 22:16), so it is step 6 (back on the network), not the "after some hours" case.

  | Report | Case | Network | Pyodide loaded | Backend ready | Ready after page opening | Retries | Storage used |
  | --- | --- | --- | --- | --- | --- | --- | --- |
  | E | icon, new build, service worker installed | on | 3.7 s | 6.9 s | 7.3 s | 0 | 19.9 MB |
  | F | icon, after a force close | airplane mode | 3.1 s | 6.0 s | 6.3 s | 0 | 19.9 MB |
  | G | icon, after a restart of the iPad | airplane mode | 3.6 s | 6.7 s | 7.4 s | 0 | 19.9 MB |
  | H | icon, back on the network | on | 3.0 s | 5.9 s | 6.3 s | 0 | 19.9 MB |

  In the four reports: installed app from the icon, persistent storage granted, database loaded with no problem (`compta-1796498907403.db`, 128 KB, plus `current-database.txt`, the same file as in the first run), service worker active and answering the page, cache of 174 files, no error, the user agent unchanged (`Macintosh; Intel Mac OS X`). The bar of 10 s holds in all four, offline included. The first opening after a restart is 7.4 s (G) against 21.6 s in the first run (D): the procedure's pause of 2 minutes after the restart is the difference; the slow D start was the iPad not having settled. Storage used went from 128 KB to 19.9 MB: it now counts the cache of the app.
  Not tested yet: back in the app after some hours (H was not that), a week without opening, the update of an installed app to a new build, replacing the database from Réglages on the iPad, memory and responsiveness of « Le mois » and « À classer » beyond "it works", many reloads for the retries.
