# Journal des modifications

Tous les changements notables de compta-maison sont notés ici. Le format suit [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/) et le projet suit la [gestion sémantique de version](https://semver.org/lang/fr/).

## [Non publié]

### Ajouté

- Réglages, comptes :
  - Le code d'un compte peut être changé ; l'ancien code reste reconnu dans les noms de relevés.
  - Enregistrer un compte importe aussitôt les relevés déjà déposés qui le désignent désormais.
- Importer : un relevé ignoré dit pourquoi et, si son compte n'existe pas encore, propose de le créer.
- À classer : une opération qui ressemble à un virement, sans opération correspondante sur un autre compte, explique comment la rattacher.
- Le mois :
  - « Où part l'argent » rappelle sous chaque catégorie les descriptions de ses plus grosses dépenses.
  - Le détail par catégorie, le rapport PDF et la page pour téléphone affichent la description de chaque opération.

- Tablette : l'application s'installe sur une tablette, s'ouvre sans réseau et permet de consulter et de modifier une copie des comptes ; l'import et les exports y sont grisés, un bandeau annonce une nouvelle version prête et « À classer » y masque les raccourcis clavier et agrandit ses boutons.

### Modifié

- Transactions : les filtres et les actions sur les lignes cochées restent en haut de l'écran pendant le défilement.

### Corrigé

- Une page n'affiche plus par moments « Serveur injoignable » ou « Erreur 500 » après quelques secondes sans action, alors que l'application tourne.
- Règles : la liste des catégories d'une règle n'est plus coupée quand peu de règles sont affichées.

## [0.3.0] - 2026-11-21

### Ajouté

- Budget : « Proposer des objectifs » calcule un objectif par groupe à partir du revenu et des dépenses moyennes, avec une part d'épargne réglable, et ne l'enregistre que si vous le validez ; les objectifs déjà fixés sont gardés.

### Modifié

- « Le mois » : le détail par catégorie trace un trait vertical par niveau et surligne la ligne sous la souris, pour relier plus facilement un libellé à son montant.

### Supprimé

- La page « Récurrents » (les flux qui reviennent chaque mois) et la ligne d'écarts qui la signalait sur « Le mois ».

### Corrigé

- Graphique des flux : les bandes d'une catégorie sans sous-catégorie, ainsi que celles vers « Épargne » et « Reste », passent à côté des sous-catégories au lieu de les traverser, ce qui réduit les croisements.

## [0.2.0] - 2026-11-18

### Corrigé

- Import :
  - Un relevé envoyé avec un nom de compte contenant un chemin ne peut plus être enregistré en dehors du dossier des relevés.
  - La liste des comptes ne propose plus les comptes d'épargne sans relevé.
- Virements et épargne :
  - Un versement vers un livret externe n'est plus compté à la fois comme dépense et comme épargne après un « pas un virement » suivi de l'ajout du motif de dépôt.
  - Changer les marqueurs de virement met à jour les catégories des opérations qui deviennent, ou cessent d'être, des virements.
- Catégories :
  - Supprimer une catégorie qui portait la règle de salaire remet les mois budgétaires à jour.
  - Un nom de catégorie ne peut plus contenir « / » entouré d'espaces, ni reprendre le nom d'une autre catégorie de premier niveau.
  - Cocher une règle ou un classement manuel, puis le supprimer, ne bloque plus le déplacement qui suit.
- Réglages :
  - Enregistrer un compte d'épargne ne perd plus sa date de départ.
  - Ajouter un compte avec un code déjà utilisé est refusé au lieu d'écraser ce compte (alias, date de départ et couleur compris).
  - Quand le dossier de données est imposé et introuvable, l'écran en donne la raison.
- Budget : une dépense classée directement dans « Épargne » apparaît dans les dépenses sans objectif au lieu de disparaître de la vue.
- Graphique des flux : une catégorie imbriquée nommée « Épargne » ou « Déficit » n'est plus perdue, et les entrées d'une vraie catégorie « Déficit » (un emprunt par exemple) comptent comme des revenus, pas comme de la désépargne.
- À classer :
  - Après l'association de deux opérations en virement, la case cochée ne reste plus affichée.
  - Rendre une règle de compte valable pour tous les comptes annonce, avant l'enregistrement, les conflits que cela crée.
  - Une opération scindée avec un montant démesuré est refusée proprement au lieu de provoquer une erreur.
- Sauvegardes et configuration :
  - Reconstruire la base depuis la dernière sauvegarde ne reprend plus la configuration d'avant le dernier « Enregistrer la configuration ».
  - Les fichiers de profils bancaires et de réglages enregistrés avec un BOM sont lus normalement.
  - Les classements manuels retrouvent leurs opérations même quand le libellé finit par des espaces.

## [0.1.0] - 2026-09-25

### Ajouté

- Import : dépôt de relevés bancaires CSV (formats de banque configurables), opérations déjà connues ignorées, relevés archivés, avertissements en cas de trou ou de début de compte tardif.
- Catégories et règles : règles par morceau de libellé (limitables à un compte), page « À classer » pour traiter les opérations par groupes avec suggestions et scission en deux parts, conflits de règles signalés, objectifs de budget par catégorie.
- Virements : détection des virements entre comptes, association à la main, suivi de l'épargne d'un livret externe (celui d'un enfant par exemple).
- Mois budgétaires calés sur le versement du salaire plutôt que sur le calendrier.
- Analyse : « Le mois » (revenus, dépenses, épargne, reste, flux d'argent), Budget, Récurrents, Statistiques (moyennes mensuelles et derniers mois).
- Export : rapport PDF imprimable et page HTML autonome pour téléphone.
- Réglages : comptes, marqueurs de virement, sauvegarde de la configuration et des opérations, choix du dossier de données.
- Aide : guide d'utilisation intégré.
