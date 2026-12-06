# Tablet: everything left to do on the iPad to close the port

Written for the owner, who runs these tests alone on the iPad Pro 11-inch 2nd generation (iPadOS 27.0.1). It lists, in order, every test that only the iPad can answer, with what to do, what to expect and what to write down. The exact steps of two of them already have their own document: `docs/tablet-port/offline-test.md` (done on 2026-12-05) and `docs/tablet-port/real-database.md` (step 1 below). At the end: a sheet to fill in and the prompt to give Claude to record the results.

Rules that hold for the whole document:

- Never write a figure of the real books (amounts, labels, account names) in a note you paste back, a commit or a chat. The diagnostics report holds sizes and timings only; the comparison with the PC is reported as "equal" or "different".
- The test PC (the one that serves the app) must be on the same network and have the current export. The export is built from the latest `main` (the app code last changed in commit `a4814f8`; later commits are notes only); steps 1 and 2 of `offline-test.md` (build, archive, replace, start the server) bring it there.
- Until the database of the tablet can be exported (not built), write only on the demo database: step 0 is the only step that edits, and it comes before the real database is loaded. On the real copy, do not classify, rename or delete anything.
- "Report" means: Réglages > « Base de la tablette » > « Diagnostic de la tablette » > « Copier le rapport », pasted in a note with the time written above it.
- If a step shows a blank page or an error text, stop, write the exact text, copy the report if the diagnostics page opens, and go on to the next step only if it says so. The way out of a bad service worker is on the diagnostics page: « Retirer ou remettre le service worker ».

## Overview and order

| Step | Test | Needs the PC server | Time of your day | Needs a new build |
| --- | --- | --- | --- | --- |
| 0 | Update to the current build, then edit on the demo database and try « À classer » by touch | yes | 40 minutes, before step 1 | yes (the build from `main`) |
| 1 | Real database: copy, load, replace from Réglages | yes | 40 minutes, one evening | no |
| 2 | Smoothness: « Le mois » and « À classer », 10 minutes of use | no | 15 minutes, right after step 1 | no |
| 3 | Reloads: count the retries over 20 reloads | no | 10 minutes, right after step 2 | no |
| 4 | Update of the installed app, again | yes | 15 minutes, only if Claude announces another build after step 0 | yes |
| 5 | Back after some hours | no | 2 minutes of work, 4 hours or more of waiting | no |
| 6 | A week without opening | no | 2 minutes of work, 7 days of waiting | no |
| 7 | Optional: a month without opening | no | 2 minutes of work, 30 days of waiting | no |

Why this order: step 0 puts the current build on the iPad (it is the final build unless Claude announces another one) and tries the writes on the demo database, which a failure cannot hurt. Step 1 then puts the real database in the app, so steps 2 and 3 are measured on a realistic file. Step 5 can start any time after step 1. Step 6 starts at the end of step 1 (the day it ends is day 0), or at the end of step 4 if there is one.

## 0. Update to the current build, then edit on the demo database

The iPad still holds the demo database and an older build. Nothing real is at risk here. You need the server of `offline-test.md` (steps 1 and 2 there: build from `main`, archive, replace `frontend\out`, start the server with `--offer` on the demo database).

**0a. Update.** Follow step 4 below (reports M, N and O), with the demo database in place of the real one. What is new in the build, to tell the old from the new: « Exporter CSV » of Transactions is greyed out, and « À classer » shows no keyboard hint bar under its title (it shows on a PC, not on the iPad). The amber banner « nouvelle version prête » is part of this build: it does not exist in the version you update from, so it only appears at the update after this one (step N must still say on the diagnostics page that a version waits).

**0b. Edit.** After each action, force close the app, open it from the icon and check that the change is still there. Do all of it in the demo database:

1. Catégories: add a sub-category under a leaf, rename it, delete it.
2. « À classer », the group of one operation: tap the suggestion, then « Valider ». Tap « Annuler » in the toast: the group is back.
3. « À classer », tick « Tous les mois » to get a group of several operations (« CARTE MARCHE DU SAMEDI », 7 operations): tick two operations, choose a category, « Valider »; then tap « Classer seule » on another one and class it.
4. Budget: set a target on a category, then clear it.
5. Réglages: the two « Sauvegarde » buttons and « Exporter CSV » of Transactions are greyed out and do nothing when tapped.
6. Réglages > « Base de la tablette » > « Diagnostic de la tablette » after the last edit: only one `compta-*.db` is listed. Copy the report: report S.

**0c. « À classer » by touch.** On the same page, with your fingers only:

1. Is the keyboard hint bar absent? Are the check boxes, the two mode buttons, « Classer seule », « Scinder » and the result lines easy to hit (they were made 44 px tall)? Write the ones that still miss.
2. Does the on-screen keyboard open by itself when you change group, when you tap a result or the suggestion, when you tap « Classer seule »? Write yes or no for each of the three: this decides whether the search field must stop taking the focus (`backlog/feat/tablet-edit.md`).
3. Is anything cut off or unreadable at 1194 x 834 on this page? (The long labels of the real data are looked at in step 2.)

Write down: reports M, N, O and S, the result of each action of 0b (OK or the text shown), the three yes/no of 0c.2, the controls that still miss in 0c.1.

Success: every edit survives a force close, the update works as in step 4, no blank page.

## 1. Real database: copy, load, replace from Réglages

Follow `docs/tablet-port/real-database.md` from "Before you start" to the end. It covers the file copy with the PC application stopped, the server `--offer`, the download in Safari to « Sur mon iPad » (not iCloud Drive), the loading from Réglages (this is the "replace the database from Réglages on the iPad" test: the demo database is replaced by the real one, after the French confirmation), the comparison of the four cards with the PC, reports I and J, the deletion of every copy and the check with no network.

Also check, because it was never tried on the iPad:

1. At the confirmation, press « Annuler » once: nothing must change and the demo (or current) database must still be there.
2. After the replacement, Réglages > « Base de la tablette » > « Diagnostic de la tablette »: the file name of the database is new (another `compta-<number>.db`) and only one `compta-*.db` is listed, so the old file was deleted.

Write down: reports I and J, the size of `compta.db` shown in Files, equal or different for the cards and for a page of Transactions, and that every copy was deleted.

Success: the page shows the same figures as the PC, `Chargée : oui`, `Problème : aucun`, and « Prêt après l'ouverture de la page » under 10 s in report J (after a force close). If it is slower than 10 s with the real file, write the figure: it is the first real measure of the whole-file copy, and Claude decides if a lever is needed.

## 2. Smoothness with the real data

The app is open from its icon, with the real database, airplane mode off or on (it does not matter). Nothing here needs the PC. The aim is to find out if the app stays usable and is not discarded by iPadOS, which would send it back to « Démarrage de l'application... ».

1. « Le mois »: open it, change the month with the month selector 5 times (forward and back). Scroll down to the Sankey and the balance tree. Write the longest wait you saw between a tap and the new figures: under 1 s, 1 to 3 s, more than 3 s.
2. « À classer »: open it, scroll the whole list, open the first group, close it. Same wait question. Also note whether a long operation label is cut off with « ... » (in the group's operation list and in Transactions): say only "cut" or "readable", never the label. Do not classify anything: edits on the real copy have no backup yet (the export of the tablet database is not built).
3. Open each other page once (Budget, Statistiques, Transactions, Catégories, Règles, Importer, Export, Réglages, Aide), then « Le mois » and « À classer » again.
4. Use the app like this for 10 minutes in total, without closing it. Watch for the screen « Démarrage de l'application... » appearing by itself: it means iPadOS stopped the page and the backend started again. Count how many times.
5. Report K at the end of the 10 minutes.

Write down: the three waits (« Le mois », month change, « À classer »), any lag when scrolling or when the keyboard or the share bar opens, how many unexpected restarts, report K.

Success: no wait over 3 s, no unexpected restart, no page cut off at 1194 x 834. Note any control that is too small for a finger or that needs a hover.

The time of `recompute_all` and of a write (the whole file is stored again after each one) is not measured by these tests; it stays open in `tablet-edit`.

## 3. Reloads: count the retries

The browser sometimes cancels downloads in flight and the Worker then downloads again (`tablet-cancelled-downloads`). The line « Téléchargements relancés » of the diagnostics page shows the count for the current start only, so each reload is read on its own.

1. Open the diagnostics page and press « Recharger ». When the page is back (about 7 s), read the line « Téléchargements relancés » in the section « Démarrage du backend ». If the page does not come back on the diagnostics page, open it again from Réglages.
2. Do it 20 times. After each reload write one character in a note: `0` if the line says 0, or the figure if not.
3. After the 20th, copy the report: report L.

Write down: the 20 figures, and report L. Success: the retries are enough, whatever the count, as long as every start ends with « Dernière erreur : aucune » and the app opens. A start that fails (blank page, error text) is the important finding: write the number of the reload.

## 4. Update of the installed app

Aim: a new build on the PC reaches the iPad without losing the database, and the owner's way of applying it works. On desktop the new build waits and takes over after the browser is closed; here the closing is a force close from the app switcher.

Start when Claude tells you a new build is ready (for the first time: step 0a, on the demo database; the commit is the one named in the rules above, and what is visibly new is listed in 0a). Then:

1. Before: open the app, open the diagnostics page, note the cache name in « Service worker (ouverture hors ligne) » (`compta-<12 characters>`) and copy the report: report M.
2. On the development PC and the test PC, put the new export in place as in steps 1 and 2 of `offline-test.md` (build, archive, copy, replace `frontend\out`, start the server). If Claude says the export is already on the test PC, only start the server.
3. On the iPad, airplane mode off, open the app from its icon. It must open as before, on the old version (the visible novelty is not there yet). Open the diagnostics page and wait 2 minutes with the app in front: the section « Service worker » must say that a new version waits. Copy the report: report N.
4. Close the app by force (app switcher), open it from the icon. Expected: the new version is in charge (the visible novelty is there), « Base de données : chargée » with the same file name as in report M, and the cache has a new name with the old one gone (only one `compta-` cache). Copy the report: report O.
5. Airplane mode on, force close, open: the new version opens offline. Airplane mode off.

Write down: reports M, N, O, whether the novelty appeared only after the force close, and whether anything in the database changed (the file name must be the same, the figures too).

Success: M and O show two different cache names, the database file is unchanged, N says a version waits, step 5 works. A blank page or the loading screen of the database is a failure: write the text, and keep reports.

## 5. Back after some hours

Aim: iPadOS may discard the app after hours in another app, and the whole start-up is paid again. The bar is still 10 s.

1. From step 1 (or any time after it), leave the app in the background: do not force close it. Use the iPad normally for at least 4 hours (other apps, the screen locked at times). Airplane mode off. The server on the PC may be on or off.
2. Open the app from its icon. Look at the screen: did « Démarrage de l'application... » show? Time it with the clock of the iPad if it did.
3. Copy the report: report P.

Write down: whether the loading screen showed, how long the wait was, and report P (its « Prêt après l'ouverture de la page » and « Base de données » lines).

Success: opens with « Le mois », database loaded, start under 10 s. Also do it once after a night if you can (a longer case, note it as such).

## 6. A week without opening

Aim: WebKit documents a cap of 7 days for the storage of a site left unused, with a separate counter for home-screen apps, and does not say if OPFS is covered (`tablet-database-persistence`). Here is the real answer.

1. Do it after step 1 (and step 4 if there is one), with the final build and the real database. Day 0 is the day of the last time you open the app. Write that date and the time, and the file name of the database from the last report (`compta-<number>.db`).
2. For 7 days do not open the app, and do not open the address of the app in Safari either. Use the iPad normally otherwise, restarts included. Do not remove the icon.
3. On day 7 or later (write the exact date), airplane mode on, open the app from its icon. Expected: « Le mois » with the real figures, with no loading screen of the database. Copy the report: report Q.
4. Airplane mode off. If the app asks for a database, the storage was cleared: that is the finding, write it, and reload the database from the PC (step 1 of `real-database.md`).

Write down: the two dates, the file name before and after, report Q, and the service worker lines (still active, cache still of 174 files or the new count).

Success: database, service worker and cache are all still there after 7 days.

## 7. Optional: a month without opening

Same as step 6 with 30 days (day 0 is the last time you open the app, which may be the day after step 6). It is only needed if you plan to leave the app unused for weeks. Write the result as report R.

## What stays out of this list

- Low storage on the iPad: not planned (WebKit's warning is hard to reproduce); noted in `tablet-database-persistence`.
- The time of `recompute_all` and writes: for the edit version.
- The PC-side tasks (CI, the user guide, editing on the tablet) are for Claude, not for you.
- The WebKit check on Windows (Playwright) agreed earlier: not needed once the iPad itself has answered.

## Results sheet

Fill this in as you go (OK, KO or not done; reports are pasted in the note, not here).

| Step | Date | Result | Reports | What the screen showed if KO |
| --- | --- | --- | --- | --- |
| 0a Update to the current build (demo database) | | | M, N, O | |
| 0b Edits on the demo database (6 actions, each after a force close) | | | S | |
| 0c « À classer » by touch (3 yes/no, controls that miss) | | | | |
| 1 Real database | | | I, J | |
| 1 Cancel at the confirmation | | | | |
| 2 Smoothness (3 waits, unexpected restarts) | | | K | |
| 3 Reloads (20 figures) | | | L | |
| 4 Update again (only if announced) | | | | |
| 5 Back after hours | | | P | |
| 6 One week | | | Q | |
| 7 One month (optional) | | | R | |

## Prompt to give Claude to record the results

Copy this text into a new session of Claude Code, in the repository on `main`, after the reports (or the part you have done) and the sheet are pasted below it. The prompt is in French because you write to Claude in French.

```text
Reprise du portage tablette de compta-maison, branche main. Je te donne les résultats des tests sur l'iPad décrits dans docs/tablet-port/remaining-tests.md (lis ce fichier d'abord): la fiche de résultats remplie et les rapports M à S et I à R que j'ai faits, collés plus bas. Les étapes non faites sont marquées "pas fait" dans la fiche.

À faire, dans cet ordre:
1. Lis git status et git log -5, et dis-moi en deux lignes si l'état du dépôt correspond à ce que tu attends (commits depuis le 2026-12-05, build de l'iPad).
2. Pour chaque étape faite, consigne le résultat daté (la date de la fiche, iPadOS 27.0.1) dans l'item de backlog qui la concerne, sans y mettre aucun chiffre des vrais comptes: tablet-device-test (rapports, tableau de démarrage), tablet-database-persistence (base réelle, remplacement depuis Réglages, heures, semaine, mois), tablet-cancelled-downloads (les 20 relances), tablet-installable-app (mise à jour de l'app installée), tablet-edit (les six écritures sur la base de démo, les trois oui/non du clavier à l'écran, les contrôles qui ratent: dis-moi s'il faut ensuite toucher au focus de la recherche de catégorie) et tablet-all-views-landscape (libellés coupés ou lisibles), tablet-load-database (taille de la vraie base, copie, suppression des copies), tablet-backend-in-browser (fluidité, démarrages inattendus, démarrage avec la vraie base).
3. Compare avec les critères de réussite de chaque étape du document. Pour chaque écart ou échec, cherche la cause avant tout correctif (seul l'écran de l'iPad fait foi, pas d'inspecteur) et dis-moi si le go de la pile du 2026-12-05 tient encore.
4. Supprime l'item de backlog dont la liste de tâches est entièrement faite (fichier supprimé dans le même commit, règle du projet), et mets à jour les listes "Not done" des autres. Dis-moi quelles étapes restent (par exemple la semaine ou le mois en cours) et à quelle date les relancer.
5. Rends-moi compte: un tableau étape / résultat / écart, la liste de ce qui reste à faire pour solder le portage tablette, et ce que tu proposes ensuite (par exemple les items "plus tard").
Ne commite rien: dis-moi quels fichiers commiter et je te le demande.

Résultats:
<colle ici la fiche remplie, puis les rapports I à R>
```
