# Tablet: offline test on the iPad

Second run on the iPad, after the first run of `backlog/tech/tablet-device-test.md`. It tests the offline service worker (`tablet/sw.js`): the app must open with no network, from the home-screen icon, with its database. It uses the fictional demo database only.

Before you start, on the PC that serves the app ("test PC") you need what the first run left there: a folder `<repo>` that holds `tablet/serve.mjs`, `tablet/static-server.mjs` and `frontend/`, Node, the certificates in `$HOME/compta-tablette/tls` and `$HOME/compta-tablette/demo.db`. The iPad keeps the root certificate and the installed icon from the first run. The address must be the same as in the first run: the installed app and its database belong to that address.

Commands below are for PowerShell.

## 1. On the development PC: make the export and the archive

`<repo>` is the repository folder on this PC. The branch `main` must be at the commit you want to test (the latest one, unless Claude names another).

```powershell
cd <repo>
npm run build:tablet --prefix frontend
tar -a -c -f "$HOME\compta-tablette-export.zip" -C frontend out
```

Expected last lines of the build: `service worker <12 characters> in out/sw.js: 174 files`, then `no private data in out ...`. The archive is about 12 MB. Copy `compta-tablette-export.zip` to the test PC.

## 2. On the test PC: replace the export and start the server

Stop the running server first (Ctrl+C in its window). `<zip>` is where you put the archive.

```powershell
cd <repo>
Remove-Item -Recurse -Force frontend\out
tar -xf <zip> -C frontend
node tablet/serve.mjs "$HOME/compta-tablette/tls" --offer "$HOME/compta-tablette/demo.db"
```

Leave it running. If Windows asks, allow Node on private networks.

## 3. On the iPad: install the service worker (report E)

The iPad is on the home Wi-Fi.

1. Open the app from its icon. It opens as before: this load comes from the PC and installs the service worker, which downloads the whole app (about 20 MB). Keep the app open, in front, for 2 minutes.
2. Réglages > « Base de la tablette » > « Diagnostic de la tablette ».
3. Expected, in the section « Service worker (ouverture hors ligne) »: `Service worker : actif`, `Répond à cette page : oui`, `Cache : compta-<12 characters> : 174 fichiers`, `Dernière erreur : aucune`.
4. « Copier le rapport » and paste it in a note: report E.

If it says `installation en cours` or `aucun` after 2 minutes: press « Recharger », wait 2 more minutes, copy the report anyway.

## 4. On the iPad with no network (report F)

1. On the test PC, stop the server (Ctrl+C).
2. On the iPad, switch on airplane mode (Control Center). Check that Wi-Fi is off too.
3. Close the app by force (swipe it away in the app switcher), then open it from its icon.
4. Expected: « Le mois » with its figures, a few seconds after the start. Open each page of the navigation (« Le mois », Budget, Statistiques, Transactions, « À classer », Catégories, Règles, Importer, Export, Réglages, Aide): each shows its data.
5. Open the diagnostic page, copy the report: report F. Expected: `En ligne : non`, `Ouverte depuis l'icône de l'écran d'accueil : oui`, `Chargée : oui`, `Service worker : actif`, `Répond à cette page : oui`.

## 5. After a restart of the iPad, still with no network (report G)

1. Restart the iPad (hold the power button and a volume button, slide to switch off, switch on). Airplane mode stays on.
2. When the home screen shows, leave the iPad alone for 2 minutes so it settles (in the first run, the start after a restart was slow and the app had been opened as soon as the home screen showed).
3. Open the app from its icon. Expected: « Le mois » with its figures.
4. Open the diagnostic page, copy the report: report G.

## 6. Back on the network

1. Switch airplane mode off. On the test PC start the server again (same command as in step 2).
2. Open the app from its icon. Expected: it opens as before and the diagnostic page shows no error.

## 7. Optional: back after some hours (report H)

Leave the app in the background, use the iPad normally for a few hours (airplane mode off, server stopped or not), then open the app from its icon. Write down whether the loading screen « Démarrage de l'application... » showed, and copy the diagnostic report: report H.

## What to bring back

- Reports E, F and G (and H if done).
- For any step that did not go as written, what the screen showed: the exact text, or "blank page".

## If the app shows a blank page or an error offline

Switch airplane mode off, open the app (it comes from the PC again), open the diagnostic page and press « Retirer ou remettre le service worker »: the app then asks the PC at every opening, as before. Copy the report before pressing it, and write down which step failed.

## Not covered here

The update of an installed app to a new build (a new version waits until the app is closed and opened again) was checked on desktop only. A week without opening the app is checked in `backlog/tech/tablet-database-persistence.md`.
