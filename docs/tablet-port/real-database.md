# Tablet: copy the real database to the iPad

Third run on the iPad, after the offline run (`docs/tablet-port/offline-test.md`). It puts a copy of the real `compta.db` in the installed app. The minimum protection it follows is in `docs/tablet-port/spec.md` section 2. The copy goes from the PC to the tablet only, and the tablet is editable since 2026-12-06 with no backup yet: **do not edit the real copy on the iPad until the database export exists** (`backlog/feat/tablet-database-backup.md`). To refresh the tablet later, do this procedure again.

Never write the real path of the data folder, the file or its figures in a tracked file, a commit message or a chat. `<data folder>` below is the folder that holds `compta.db` on the development PC.

## Before you start

- The iPad has a passcode (Settings > Face ID and Passcode, or Touch ID and Passcode).
- In Settings, Safari downloads go to « Sur mon iPad », not to iCloud Drive (the setting is called Downloads under Safari, its place changes between iPadOS versions). With iCloud Drive the file would leave the iPad.
- The app on the tablet and the database must come from the same version: the tablet refuses a database with another schema. Build the export from the same commit as the PC application you copy the database from (`npm run build:tablet --prefix frontend`, then steps 1 and 2 of the offline procedure to send it to the test PC).
- The server on the test PC runs without `--offer` until step 3.

## 1. On the development PC: copy the file

1. Stop the PC application (`./dev.ps1`: Ctrl+C), so nothing writes to the database during the copy.
2. Copy `<data folder>\compta.db` to a folder outside the repository, for example `$HOME\compta-tablette\compta.db`. Copy only that file: `config/`, `inputs/` and `backups/` stay on the PC.
3. If the server runs on another PC than this one, take the file there by USB key or over the home network. Not by e-mail, a cloud folder or a messaging app.

## 2. On the test PC: offer the file

Stop the running server (Ctrl+C), then start it with the file:

```powershell
cd <repo>
node tablet/serve.mjs "$HOME/compta-tablette/tls" --offer "$HOME/compta-tablette/compta.db"
```

The last line prints the address of the offered file: `https://<address>:8443/fichier/compta.db`.

## 3. On the iPad: bring the file and load it

1. In Safari open `https://<address>:8443/fichier/compta.db` and accept the download.
2. Open the Files app and check the file is under « Sur mon iPad > Téléchargements », not under iCloud Drive. If it is in iCloud Drive, delete it there and fix the Safari setting above before you go on.
3. Open the app from its icon. Réglages > « Base de la tablette », replace the database, choose `compta.db` in Files, confirm the French question. Expected: the page reloads on « Le mois » with the real figures.
4. If the app answers with a French refusal (another version, not a SQLite file): stop, write down the exact text, and go to step 5 anyway. The most likely cause is an export built from another commit than the PC application.

## 4. Check what the iPad shows (report I)

1. Compare the four cards of « Le mois » (Revenus, Dépenses, Épargne, Reste) for one month with the PC application: they must be equal. Do the same for one page of « Transactions ».
2. Open each page of the navigation: each shows its data.
3. Réglages > « Base de la tablette » > « Diagnostic de la tablette » > « Copier le rapport », paste it in a note: report I. It holds sizes and timings, no figure of the books. Expected: `Chargée : oui`, `Problème : aucun`, `Prêt après l'ouverture de la page` under 10 s (the bar). Close the app by force, open it again, copy the report once more: report J. Note the size of `compta.db` (shown in Files) next to them: it is the first measure of the whole-file copy on a real database.

## 5. Clean up

1. Files: delete `compta.db` from « Sur mon iPad », then empty « Supprimés récemment » (Files keeps a deleted file there for 30 days).
2. Test PC: stop the server (Ctrl+C), delete its copy `compta.db`, and start it again without `--offer` if you want the app served.
3. Development PC and USB key: delete the copy in `$HOME\compta-tablette\` and on the key.
4. Restart the PC application.

## 6. After a force close, with no network

Switch airplane mode on, close the app by force, open it from the icon: « Le mois » shows the same figures. Switch airplane mode off.

## What to bring back

- Reports I and J, the size of `compta.db`, and the result of the comparison of step 4.1 (equal or not, never the figures).
- For any step that did not go as written, what the screen showed: the exact text, or "blank page".
- That the copies were deleted (step 5), so the backlog can note it.
