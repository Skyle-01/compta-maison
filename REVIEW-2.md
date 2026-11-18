# Revue de code, seconde passe (2026-11-18)

Aucun fichier de code modifie, rien commite. REVIEW.md n'a pas ete lu. Tout le code source a ete couvert (backend app/core, app/api, db, schemas, scripts, tests; frontend lib, components, app), par 6 sous-agents Explore, plus mes propres lectures.

## Etat apres corrections (2026-11-18, meme session)

Constats 1 a 9 appliques, 10 en partie. Checks sur l'arbre final: pytest 513 passed, ruff check et format OK, eslint OK, build OK, vitest 19 fichiers / 183 tests passed.

- Constat 1: filtre `real_flow_clause` dans `apply_rules_in`, `apply_rules_in` relance apres `pair_manually` et `set_transfer_mode`, `_shadowed` aligne; test `test_transfer_carries_no_category_until_released` (echoue sans la correction), test `_shadowed` des virements mis a jour.
- Constat 2: borne `le=1_000_000_000` sur `budget_target`, `allow_inf_nan=False` sur `split_amount`. Decouverte en testant: la borne seule ne suffit pas, la reponse 422 recopiait `input: inf` que JSON ne sait pas encoder (500 maintenu). `french_validation_errors` ne renvoie plus `input` (personne ne le lit); `_format` n'ecrit plus 1e+09. Item backlog supprime.
- Constat 3: `month` de l'export valide en `AAAA-MM`. Constat 4: tirets cadratins remplaces dans le code non test (backend et frontend, 42 occurrences) et deux apostrophes typographiques recentes. Constats 5, 6, 7, 8 appliques. Constat 9: tests des gardes d'import des divisions et du refus de cible (mutation verifiee). Constat 10: `_ids` factorise; `_mystery` et l'en-tete CSV x25 non traites (valeur faible).
- Constat 11 (vitest): c'est un point deja suivi, backlog/tech/vitest-intermittent-config-error.md (une ligne de progression ajoutee). Les echecs ("reading 'config'") sont apparus juste apres d'autres outils (pytest, ruff, eslint, build), parfois pendant que pytest tournait; la suite complete passe une fois la machine au repos. Cause non isolee.
- Note: les sections ci-dessous decrivent l'etat AVANT les corrections (lancement initial: "Aucun fichier de code modifie", pytest 503, vitest en echec); l'item backlog category-target-accepts-infinity.md cite plus bas a ete supprime avec le correctif.
- Reste a faire hors de cette session: `CLAUDE.md` indique que `french_validation_errors` garde "response shape unchanged" (maintenant sans `input`); a corriger avec votre accord. Les points de REVIEW.md n'ont pas ete traites.

## Resume

- Projet sain: aucun bug bloquant, aucun constat "important" apres verification. 11 constats gardes, tous mineurs.
- Le seul defaut de logique metier verifie: `apply_rules_in` categorise aussi les jambes de virement (categorize.py:58-63), contre la regle "pas de categorie sur un virement". Les totaux restent justes (tous les agregats filtrent `real_flow_clause`).
- Le seul defaut de robustesse HTTP reproduit: `budget_target` infini ou geant renvoie 500 (deja suivi dans backlog/bug/category-target-accepts-infinity.md).
- Check en echec ici: `npm test` (vitest), cause non identifiee, intermittente, voir plus bas.
- Reste: ecarts aux regles globales (tirets cadratins, apostrophes typographiques, un "vs" anglais) et un peu de duplication dans les tests.

## Resultats des checks

Chaque check lance dans sa propre commande, code de sortie lu directement (sans pipe), sauf pytest (sortie redirigee dans un fichier, code ecrit par `echo $?`).

| Check | Resultat |
|---|---|
| `pytest backend/tests` | 503 passed, exit 0 (106 s) |
| `ruff check backend` | All checks passed, exit 0 |
| `ruff format --check backend` | 60 files already formatted, exit 0 |
| `npm run lint --prefix frontend` | exit 0 |
| `npm run build --prefix frontend` | exit 0 (Next 16.3.6, TypeScript OK, 16 pages) |
| `npm test --prefix frontend` (vitest 5.0.2) | **exit 1**: 19 fichiers en echec, "no tests", `TypeError: Cannot read properties of undefined (reading 'config')` a la ligne du premier `describe` de chaque fichier |

Vitest, ce qui a ete observe: l'echec touche tous les fichiers, y compris un fichier seul (`vitest run src/lib/ruleForm.test.ts`). Deux lancements isoles (`--pool=threads`, puis `--no-isolate`) ont passe (4 tests), puis les memes options ont de nouveau echoue sans changement dans le depot (`git status` propre). `--pool=forks`, `--maxWorkers=1` et `--no-cache` n'aident pas. Environnement: Node 24.13.0, Windows, vite 8.3.1; la CI utilise Node 22, donc elle n'est pas forcement touchee. Cause non etablie (statut: observe pour l'echec, inconnu pour la cause). Je ne peux donc pas affirmer que les tests frontend passent aujourd'hui sur cette machine.

## Constats gardes

Verdicts: les trois constats que j'avais classes "important" a priori ont ete soumis a un sous-agent independant (fichier, lignes, affirmation seulement). Aucun n'est reste "important" (impact reel plus etroit que suppose). Les autres sont mineurs et n'ont pas besoin de verification selon la consigne; leur statut est precise.

### Mineur

1. **backend/app/core/categorize.py:58-63** (+ transfers.py:372 et :427, rule_issues.py:84). Probleme: l'UPDATE d'`apply_rules_in` n'a pas de filtre sur `kind`, donc les jambes de virement recoivent `category_id`/`rule_id`, alors que CLAUDE.md dit "transfers have no category by design". Scenario: regles globales "ALPHA" -> Courses et "BETA" -> Loisirs; deux jambes de virement "VIR ALPHA BETA" appairees recoivent Courses (conflit non detecte, `find_conflicts` ne regarde que les flux reels); apres `set_transfer_mode(debit, 'none')` la ligne devenue depense garde Courses et `rule_id`, au lieu de rester non classee comme tout conflit. Autre effet: le compteur d'operations d'une regle (rules.py:20-22) compte aussi des jambes de virement. Statut: infere par lecture, mecanisme confirme par le sous-agent (non reproduit par lui; un autre agent l'a reproduit sur une base jetable). Totaux non faux (category_tree, budget_status, etc. filtrent `real_flow_clause`: categorize.py:148, 312, 317, 421). Correction minimale: ajouter `AND kind IN ('income', 'expense')` a l'UPDATE (0 ligne nette). Pour couvrir aussi le deblocage, faire appeler `apply_rules_in` par `pair_manually` et `set_transfer_mode` (+3 lignes). Verdict sous-agent: CONFIRME (mecanisme), impact etroit.

2. **backend/app/schemas.py:235 et backend/app/db.py:192** (+ api/transactions.py:365 pour `split_amount`). Probleme: `budget_target` accepte `Infinity`/`1e999`/`1e300`; `to_cents` leve `OverflowError` (inf) ou SQLite refuse l'entier trop grand. Scenario: `PUT /api/categories/{id}/target {"budget_target": 1e300}` donne 500 au lieu d'un 422 francais; meme chose pour `split_amount: Infinity` (1e300 est refuse proprement par le controle de plage). Statut: observe (reproduit le 2026-11-18 dans le backlog), confirme par lecture du code par le sous-agent. Correction: `Field(gt=0, le=1_000_000_000)` sur `CategoryTargetIn` et borne equivalente sur `split_amount` (0 ligne nette). Deja suivi: backlog/bug/category-target-accepts-infinity.md. Verdict: CONFIRME.

3. **backend/app/api/transactions.py:253 et :305**. Probleme: le parametre `month` non valide va dans le nom du fichier CSV de l'en-tete `Content-Disposition`, encode en latin-1 par Starlette. Scenario: `GET /api/transactions/export?month=EUR-symbole-non-latin1` (par exemple le caractere euro) donne 500 (UnicodeEncodeError). Statut: observe par le sous-agent (TestClient). Le frontend n'envoie que des mois valides; impact limite a un appel manuel. Correction: `month: Annotated[str | None, Query(pattern=r"^\d{4}-\d{2}$")] = None` (0 ligne nette). Verdict: non soumis (mineur).

4. **Regles globales du CLAUDE.md utilisateur: tiret cadratin et apostrophe typographique**. Probleme: 24 tirets cadratins dans backend/app (db.py:7, categorize.py:9, transfers.py:6, dashboard.py:1, transactions.py:1) et 18 dans frontend/src hors tests (api.ts:4, MoneyFlowChart.tsx:6, CategoryPicker.tsx:2, import/page.tsx:2, moneyFlow.ts:2, settings/page.tsx:1, transactions/page.tsx:1), dont des chaines visibles par l'utilisateur: import/page.tsx:202 et :228, settings/page.tsx:514, transactions/page.tsx:154, CategoryPicker.tsx:25 et :118, api.ts:454 et :459 ("Serveur injoignable ..."). Apostrophes U+2019 dans lib/averages.ts:8 ("Tout l'historique", ligne ecrite le 2026-10-05, donc recente), lib/api.ts:454, 459, et backend api/config.py:20, api/imports.py:72, api/categories.py:73, 99, 220, 311, 324. Scenario: la regle "jamais de tiret cadratin" est violee a des lignes exactes; le hook global rejette ces caracteres a l'ecriture. Statut: observe (grep). Correction: remplacer par "-", une virgule ou l'apostrophe ASCII (0 ligne nette). Note: le CLAUDE.md projet dit que les anciennes lignes gardent U+2019; ne les toucher que quand on edite la ligne, mais le tiret cadratin n'a pas cette exception.

5. **frontend/src/app/page.tsx:39 et :45**. Probleme: texte visible en anglais "vs" ("hausse 120,00 EUR vs avr."). Statut: observe. Correction: "par rapport a" (0 ligne nette).

6. **frontend/src/components/RuleOperations.tsx:30**. Probleme: "Afficher plus" ajoute la page a `items.length` sans garde; un double clic rapide ajoute deux fois la meme page (lignes en double, cles React dupliquees ligne 47). Scenario: regle avec plus de 20 operations, double clic sur "Afficher plus": les 20 operations suivantes apparaissent deux fois. Statut: infere (pas execute dans un navigateur). Correction: `setItems((prev) => (offset === 0 ? page.items : [...prev.slice(0, offset), ...page.items]))` (0 ligne nette).

7. **frontend/src/app/export/page.tsx:62**. Probleme: avec les popups bloquees, `window.open` renvoie `null`, `if (preview)` prend la branche "telecharger". Scenario: clic sur "Apercu" popups bloquees: un fichier .html est telecharge au lieu d'un apercu. Statut: infere. Correction: tester `action === "preview"` au lieu de `preview` (0 ligne nette).

8. **backend/app/api/rules.py:41-48**. Probleme: le parametre `with_conflicts` de `_get_one` est mort, les deux appelants (:121, :147) passent `True`. Statut: observe (grep). Correction: supprimer le parametre et le `if` (-1 ligne nette).

9. **backend/scripts/import_csv.py:272-286** (+ backend/tests/test_splits.py:199-211, test_api_categories.py:363-374). Probleme: les gardes de l'import d'une division dans `overrides.csv` (`split_id != category_id`, `0 < split_cents < total`, pas de division sans categorie propre) n'ont aucun test; seul l'aller-retour valide est teste. Autre trou: le test du refus de cible sur categorie de revenus utilise un credit dans le mois courant, donc il passe que la fenetre exclue le dernier mois ou non (`_reject_non_spending_target`, categories.py:107). Scenario: une ligne `split_cents` >= montant dans un overrides.csv produirait une 1re part nulle ou negative apres reconstruction sans qu'aucun test echoue. Statut: infere (grep des tests). Correction: un test avec deux lignes invalides et une valide (+14 lignes), un test avec un remboursement le mois courant (+12 lignes).

10. **backend/tests (DRY a partir du 2e usage reel)**. Probleme: `_ids(db)` defini deux fois a l'identique dans test_transfers.py (:284 et :414); `_mystery_row` (test_reset_db.py:36) et `_mystery` (:314) quasi identiques; l'en-tete CSV `"Date operation";"Date valeur";"Libelle";"Debit";"Credit"` recopie environ 25 fois dans 10 fichiers (api_helpers.py le definit deja, test_account_start_date.py a son propre `HEADER`). Scenario: un changement de format demande une vingtaine d'editions. Statut: observe. Correction: un helper module-level / un `HEADER` partage (environ -6 a -10 lignes chacun).

11. **Hors perimetre du "monde reel" mais a noter: vitest** (voir Resultats des checks). Statut: observe (echec), cause inconnue. Pas de correction proposee tant que la cause n'est pas isolee; premiere action: relancer sous Node 22 (version de la CI).

## Ecartes

| Constat | Raison du rejet |
|---|---|
| Patron de regle compose d'espaces accepte par `POST/PUT /api/rules` (schemas.py:266) | Verifie: renvoie 201, mais l'UI trim le motif (ruleFormToPayload, gardes categories/page.tsx:149,153, regles/page.tsx:101, a-classer/page.tsx:158,203): cas inaccessible depuis l'app. Echoue c (validation defensive) et d. L'effet reel est bien plus faible que suppose: 1 operation sur 5 touchee seulement (double espace litteral). |
| `parse_csv` (parsing.py:213) et `recompute_budget_months` db_path (periods.py:44) sans appelant hors tests | Une trentaine d'usages dans test_parsing.py et test_periods.py; les supprimer impose de reecrire des tests. Echoue b. Le second suit le patron documente `<nom>_in(conn)` + wrapper. |
| Pas de garde anti double envoi sur "Ajouter la regle" (categories/LeafContents.tsx:52-54, :100) et "Ajouter" sous-categorie (CategoryRow.tsx:91-103, :214) | Correction a +5/+6 lignes, cout reel faible (la page Regles signale le doublon; la sous-categorie en double est refusee par UNIQUE). Echoue b. |
| Categorie parente introuvable renvoyee en 409 au lieu de 422 (categories.py:159-164) | Preference de code HTTP, correction +2 lignes. Echoue d. |
| `FIELD_LABELS` sans "type" ni "path" (errors.py:13-39): message "type : champ obligatoire" | L'UI envoie toujours ces champs; erreur uniquement par appel manuel. Echoue d. |
| `Math.round(x * 100) / 100` repete 7 fois (budget.ts, averages.ts, report.ts) | Meme expression d'une ligne; un helper serait une abstraction nouvelle. Echoue c. |
| Exports inutilises (fuzzyScore, flowColumns, DEFAULT_FILTERS, parseStored, errorDetails, 11 types dans api.ts...) | Enlever `export` ne change rien au comportement; aucun cout reel. Echoue d. |
| `ruleLink` (triage.ts:108) et `rulesPageLink` (rules.ts:38) | Meme corps mais chemins differents: DRY d'apparence. |
| `categories/page.tsx:79` et `regles/page.tsx:48` sans garde d'id de requete | La course demande deux changements dans une meme requete; la garde ajouterait des lignes. Echoue b et d. |
| `import/page.tsx:42` et DataDirSection avalent une erreur dans `.catch` | Le repli (compte infere) fonctionne; cout faible. |
| `reparentOptions` propose une feuille racine peuplee (refusee en 422 par le serveur) | Le front n'a pas l'information; correction non minimale. |
| `_parse_number` traite "nan" comme 0.0 (parsing.py) | Chemin historique gele (hash), entree irrealiste. |
| `label_key` perd les lettres sans decomposition (OE, AE, O barre) | Effet minime sur le regroupement. |
| `sys.exit(PROBLEM or NOT_CONFIGURED)` non teste (reset_db.py:228, import_inputs.py:67) | Garde triviale. |
| test_transfers.py:337-402 garde une copie naive de la regle d'appariement (oracle) | Test differentiel legitime, couple a des internes mais utile. |

## Zones saines

- Rebuild (`reset_db.py`): snapshot avant tout, base construite dans `<db>.tmp`, remplacement `os.replace` seulement a la fin, test d'echec en place (test_reset_db.py:282-299).
- Upload et archivage (`core/inputs.py`): nom de fichier reduit au basename, jamais d'ecrasement, aucun traversal; SQL partout parametre (les f-strings n'inserent que des `?` ou des clauses fixes).
- Dependances FastAPI en `Annotated`, aucun `response_model=`, aucun import FastAPI dans `core/`, messages d'erreur 422/400 en francais.
- Appariement des virements, periodes de budget (bascule decembre-janvier), regroupement des conflits, moyennes mensuelles, recurrences, diagnostics de regles: lus en entier, rien a signaler.
- Route d'images `aide/img/[name]` (regex `^[a-z0-9-]+\.png$`, pas de traversal); `mobileReport.ts` echappe toutes les valeurs dynamiques, pas de `dangerouslySetInnerHTML`; dates de mois construites en heure locale, pas d'UTC; gardes de requetes perimees presentes sur les pages principales.
- Suite backend: 503 tests, aucun sans assertion, aucun dependant de l'horloge; les comportements critiques de CLAUDE.md (affectations manuelles, invariants de division, regle de compte, conflits, hash avec compteur d'occurrence, start_date, epargne, cibles de budget, dossier de donnees) sont couverts.

## Top 5 des corrections a faire en premier

1. Comprendre l'echec de `npm test` (relancer sous Node 22, comme la CI): on ne peut pas se fier aux tests frontend tant que ce n'est pas clair.
2. Borner `budget_target` et `split_amount` (schemas.py:235, :153): 0 ligne, supprime les 500 deja au backlog.
3. Filtrer `kind IN ('income', 'expense')` dans l'UPDATE d'`apply_rules_in` (categorize.py:60): 0 ligne, rend le code conforme a "pas de categorie sur un virement".
4. Remplacer les tiret cadratins et "vs" des textes visibles (import, settings, transactions, CategoryPicker, api.ts, page.tsx): 0 ligne.
5. `RuleOperations.tsx:30` et `export/page.tsx:62`: deux corrections a 0 ligne pour un double clic et un popup bloque.
