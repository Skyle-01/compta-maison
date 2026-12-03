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
- Use the fictional demo data only, until `tablet-data-protection` is done and the owner agrees to copy the real database.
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
