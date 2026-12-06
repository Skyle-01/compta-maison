# Guide de compta

Ce guide explique chaque page de l'application et les gestes courants. L'installation et les fichiers de `config/` sont décrits dans le README à la racine du dépôt (en anglais). Chaque page a un lien « ? » à côté de son titre qui renvoie ici.

## Bien démarrer

compta suit des **flux** (ce qui entre et ce qui sort), jamais des **soldes** : l'application ne sait pas combien il reste sur un compte, et ce n'est pas son but.

Les notions à connaître :

- **Compte** : un compte courant, un livret importé (relevé CSV), ou un compte d'épargne externe sans relevé (par exemple le livret d'un enfant), dont les versements sont repérés dans les libellés d'un compte courant. Chaque compte a une couleur (une pastille devant son code dans les listes d'opérations) pour les distinguer d'un coup d'œil.
- **Mois budgétaire** : il suit le salaire, pas le calendrier. Un crédit reconnu comme « salaire » (règle marquée « ancre de revenu ») ouvre un mois ; toutes les opérations jusqu'au salaire suivant lui appartiennent. Un salaire versé à partir du 15 paie le mois suivant.
- **Nature d'une opération** : revenu, dépense ou virement. Un virement interne (une sortie d'un compte et une entrée du même montant sur un autre compte, à moins de 3 jours) n'est ni un revenu ni une dépense.
- **Catégorie** : un arbre unique. On classe une opération dans une **feuille** (une catégorie sans sous-catégorie), jamais dans un groupe.
- **Règle** : un morceau de libellé (texte simple, majuscules et minuscules comptent) qui classe automatiquement les opérations qui le contiennent. Une règle peut être limitée à un compte (voir « Catégories »). Un classement fait à la main sur une opération n'est jamais écrasé par une règle.

Au premier lancement, l'application demande le **dossier de données** : indiquez son chemin complet (il est créé s'il n'existe pas). Il contient la base, la configuration, les relevés et les sauvegardes, donc toutes vos données : choisissez un dossier en dehors du code de l'application et sauvegardez-le.

Le cycle habituel : on dépose les relevés dans « Importer », on classe ce qui reste dans « À classer », puis on lit « Le mois » et le « Budget ».

La navigation regroupe les pages en trois familles : **Analyser** (Le mois, Budget, Statistiques), **Traiter** (Transactions, À classer, Catégories, Règles, Importer) et **Configurer** (Export, Réglages, Aide). Le nombre à côté de « À classer » est celui des opérations encore sans catégorie, et « Dernière opération » indique la date des relevés les plus récents.

Le **mois** et le **compte** choisis en haut des pages sont partagés : choisir juillet dans « Le mois » affiche aussi juillet dans « Budget », « Statistiques », « Transactions » et « À classer », et le choix est retenu d'une visite à l'autre. « Dernier mois » revient au mois le plus récent. Sur « Transactions », « À classer » et « Statistiques », la case « Tous les mois » retire le filtre de mois (la liste est alors grisée) ; la décocher rend le dernier mois choisi. « Le mois » et « Budget » montrent toujours un seul mois et ignorent cette case. Le filtre de compte n'existe que sur « Transactions » et « À classer », qui le partagent. Un lien qui porte un mois ou un compte, comme « Les classer » de la page « Le mois », l'emporte sur le choix retenu.

## Le mois

![La page Le mois](img/dashboard.png)

En haut, le mois affiché (liste déroulante partagée, « Dernier mois » pour revenir au plus récent) et le bouton « Exporter ». Pour une vue sur toute la période, voir « Statistiques ».

- **Les quatre cartes** : Revenus, Dépenses, Épargne et Reste. Elles se réconcilient : Revenus - Dépenses - Épargne = Reste. Les variations par rapport au mois précédent sont indiquées.
- **Reste mois par mois** : une barre par mois. Le mois affiché est en couleur pleine, le mois en cours (encore incomplet) est en pointillés. Un clic sur une barre bascule sur ce mois. Un mois « partiel » (voir ci-dessous) est signalé dans l'infobulle et dans la liste déroulante des mois.
- **Résumé du budget** : une ligne (dépenses face aux objectifs, nombre de groupes dépassés) qui mène à la page « Budget ».
- **Où part l'argent** : une ligne par grande catégorie de dépenses, la plus coûteuse d'abord, avec le montant du mois, une barre et, en petit sous le nom, la moyenne mensuelle et l'objectif s'il y en a un. Un clic sur une catégorie déplie ses sous-catégories. Un montant en gras rouge ou vert signale un mois inhabituel (dépassement d'objectif, ou au moins 20 € et 20 % d'écart avec la moyenne) ; sur le mois en cours, encore incomplet, seul un montant déjà au-dessus de son objectif ou de sa moyenne est signalé. Chaque catégorie est nette de ses remboursements : le total peut donc être plus bas que la carte Dépenses. Sous une catégorie, une ligne en italique reprend les descriptions de ses plus grosses dépenses (trois au plus, « Resto ×2 » quand plusieurs partagent la même), puis le nombre des autres opérations.
- **Flux d'argent** : un diagramme de Sankey qui part des revenus, passe par le budget et finit dans les groupes de dépenses, l'épargne et le Reste (ou le Découvert quand les sorties dépassent les entrées).
- **Détail par catégorie** : le total par catégorie, toujours déplié, avec sous chaque feuille ses opérations, chacune précédée de la pastille de couleur de son compte et suivie de sa description s'il y en a une ; les lignes d'épargne d'un compte importé portent aussi la leur. Un trait vertical par niveau relie une catégorie à ses sous-catégories et à ses opérations, et la ligne sous la souris est surlignée, pour retrouver facilement le montant d'un libellé.
- **Avertissement « non classé »** : des opérations sans catégorie faussent les totaux par catégorie. Elles se traitent dans « À classer ».

### Épargne et désépargne

Pour chaque compte d'épargne, l'application calcule le net du mois : positif, c'est de l'**épargne** (comptée dans la carte Épargne) ; négatif, c'est de la **désépargne** (un retrait, compté en déficit). Sur plusieurs mois (par exemple dans « Statistiques »), un même compte peut donc apparaître des deux côtés, sans que l'un annule l'autre.

## Budget

![La page Budget](img/budget.png)

La page « Budget » compare, pour le mois choisi (liste déroulante, « Dernier mois »), la dépense de chaque catégorie qui a un objectif à son plafond. Vert sous 90 %, orange entre 90 et 100 %, rouge au-delà. Le solde du budget (revenu de référence - objectifs de dépense - objectif d'épargne) passe au rouge s'il est négatif : c'est un avertissement, jamais un blocage. Les objectifs se fixent dans « Catégories », ou à partir d'une proposition (voir ci-dessous).

### Proposer des objectifs

En haut de la page, « Proposer des objectifs » calcule un objectif par groupe de catégories à partir de vos moyennes, sans rien enregistrer tant que vous ne cliquez pas sur « Enregistrer ». Deux réglages suffisent :

- **Épargner X % du revenu** (10 % par défaut) : cette part du revenu moyen est mise de côté, et devient l'objectif d'épargne (un minimum visé).
- **Moyennes sur** 3, 6 ou 12 mois complets (6 par défaut).

Le reste du revenu est réparti entre les groupes au prorata de leur dépense moyenne, arrondi vers le bas à 5 €. Si vous dépensez moins que ce reste, chaque objectif est simplement la dépense moyenne arrondie. Si vous dépensez plus, tous les objectifs sont réduits du même pourcentage, et la page l'indique. Le tableau montre, pour chaque groupe, la dépense moyenne, l'objectif actuel et l'objectif proposé : décochez une ligne pour ne pas l'enregistrer.

Les objectifs déjà fixés sont gardés : leur montant est retiré du reste à répartir. Cochez la ligne d'un groupe qui a son propre objectif pour le remplacer (il rejoint alors la répartition). Un groupe dont une sous-catégorie a déjà un objectif reste tel quel, puisqu'il n'y a qu'un objectif par branche.

## Statistiques

![La page Statistiques](img/statistiques.png)

La page « Statistiques » regroupe les moyennes mensuelles et les derniers mois en tableau. En haut à droite, la liste déroulante choisit le mois comparé à la moyenne ; la case « Tous les mois » masque les écarts.

**Moyennes mensuelles** : le mois moyen de chaque catégorie sur les 3, 6, 12 derniers mois complets ou « tout ». Le mois en cours est toujours exclu, car il se remplit encore, de même que les mois « partiels » : un mois est partiel tant qu'un compte courant importé n'avait pas démarré (sa date de départ, sinon sa première opération, tombe plus de 4 jours après l'ouverture du mois par le salaire). Ses totaux manquent des flux de ce compte, ils ne sont pas comparables ; ils restent comptés dans « Tous les mois ». La fenêtre peut donc compter moins de mois que demandé, et elle grandit à chaque nouveau mois complet. La colonne « Moyenne / mois » est signée (revenus moins dépenses), « Écart » compare le mois affiché à la moyenne, « Objectif » rappelle le plafond. Seule la cellule « Objectif » d'une catégorie qui a son propre objectif prend une couleur. Le bloc « Comptes d'épargne » donne, par compte, ce qui a été mis de côté par mois.

**Les derniers mois** : les 6 mois budgétaires qui se terminent par le mois affiché, côte à côte (revenus par source, dépenses par catégorie, épargne par compte, « Non classé », totaux et Reste), avec leur moyenne à droite. La colonne du mois affiché est grisée et ses montants notables sont en gras (rouge ou vert). Avec « Tous les mois », ce sont les 6 derniers mois, sans colonne grisée. La colonne « Moyenne » porte toujours sur les 12 derniers mois complets, quelle que soit la période choisie plus haut. Revenus et Dépenses y sont nets des remboursements : ils peuvent être un peu plus bas que dans « Moyennes mensuelles », le Reste est le même.

## Transactions

![La page Transactions](img/transactions.png)

La liste des opérations, avec des filtres : le mois (avec « Tous les mois »), le compte (partagé avec « À classer ») et « Sans catégorie uniquement ». Les filtres et les actions sur les lignes cochées restent en haut de l'écran pendant le défilement. La date affichée est la **date de valeur**. Le compte de chaque ligne est affiché par son code (et non plus par le nom brut du relevé), précédé de la pastille de sa couleur ; le libellé du compte s'affiche au survol.

- **Classer une opération** : cette page ne classe rien. Une ligne sans catégorie offre un lien « À classer », qui mène à la page du même nom. Pour corriger une opération déjà classée, on passe par « Catégories » : une opération classée par une règle se reclasse à la main avec « Classer à part » (dans la liste des opérations de la règle), une opération classée à la main se déclasse avec ✕ (« Opérations classées à la main »), puis elle revient dans « À classer ».
- **Opération scindée** : la ligne affiche « Courses + Maison » (le scindage se fait dans « À classer »). Changer la catégorie d'une opération scindée, la classer en masse ou la déplacer depuis la page Catégories supprime le split. L'export CSV compte une ligne par part.
- **Badges** : ⚙ indique un classement par règle, ✎ un classement manuel.
- **Associer deux opérations en virement** : cocher deux lignes (une sortie, une entrée de même montant sur deux comptes), puis « Associer en virement ». Cocher une seule ligne offre « Marquer comme virement » (virement à un seul côté). Sur une ligne déjà virement, « Dissocier » la détache et « Auto » rend la décision à la détection automatique.
- **Exporter CSV** : toutes les opérations du filtre en cours, au format d'un Excel français.

## À classer

![La page À classer](img/a-classer.png)

Les opérations sans catégorie, regroupées par libellé semblable. Pour chaque groupe, on choisit une catégorie (un clic ou Entrée la sélectionne, elle n'est appliquée qu'au clic sur « Valider » : la ligne de récapitulatif permet de vérifier, « Changer » revient à la recherche) : un groupe de plusieurs opérations propose par défaut une **règle**, une opération isolée un **classement manuel**. Une règle créée ici vaut pour tous les comptes ; le champ compte, à côté du motif, la limite à un compte.

En haut à droite, le mois (avec « Tous les mois ») et le compte limitent les opérations proposées : ils sont partagés avec « Transactions ». Ce filtre de compte est distinct du champ compte d'une règle : il choisit les opérations à voir, pas la portée de la règle. Les virements possibles sont toujours cherchés sur tous les comptes, puisque l'autre côté d'un virement est sur un autre compte.

- « Trier par » ordonne les groupes par **montant** total décroissant (par défaut) ou par **date** (le groupe dont l'opération est la plus récente en premier). Changer le tri revient au premier groupe.
- **Montant d'un groupe** : la ligne n'additionne pas les opérations. Elle affiche le montant d'une opération seule, « 3 × -12,00 € » quand elles sont identiques, ou la fourchette « de -40,00 € à -5,00 € » sinon. Le tri « Montant » utilise bien le total du groupe (affiché au survol).
- **Classer une opération à part** : un groupe de plusieurs opérations liste toutes ses opérations, chacune avec « Classer seule ». Ce bouton cible l'éditeur sur cette opération : choisir une catégorie la classe, elle seule, à la main, et le groupe garde les autres. « Annuler » ou « Revenir aux N opérations » reviennent au groupe entier, qu'on peut toujours classer d'un coup (règle ou manuel). Les cases à cocher de la liste (et celle de l'en-tête, pour tout cocher) vont plus loin : cocher plusieurs opérations les classe d'un coup, à la main, dans la même catégorie, et le groupe garde les autres. Le classement d'une seule opération cochée peut être scindé. L'en-tête « Date » de la liste inverse l'ordre (récentes d'abord par défaut, anciennes d'abord au second clic).
- **Scinder une opération** : en classement manuel d'une seule opération (isolée, ou ciblée par « Classer seule »), « Scinder » répartit l'opération entre deux catégories : indiquer le montant de la deuxième part et sa catégorie, la première part garde le reste (un ticket de caisse qui mêle courses et maison, par exemple). « Annuler le split » revient à une seule catégorie. Un virement ne se scinde pas, et un groupe entier ne se scinde pas non plus.
- Au clavier : ↑/↓ changent de groupe, Entrée choisit la catégorie proposée (la suggestion, ou le résultat surligné), une seconde Entrée valide, Alt+M bascule règle / manuel, Échap efface la saisie, puis le choix.
- « Annuler » (8 secondes, ou Alt+Z) défait le dernier classement.
- Sur un écran tactile (une tablette), la liste des raccourcis clavier est masquée et les cases, les boutons et les lignes de résultats sont plus grands pour se toucher du doigt ; chaque raccourci a son bouton à l'écran.
- **Conflit de règles** : en tête de page, les opérations qui correspondent à des règles de catégories différentes. Elles restent sans catégorie (l'application ne choisit pas). Chacune liste les règles en cause, avec un lien vers la recherche de la règle dans « Catégories » pour la corriger, et un sélecteur pour la classer à la main. Lors de la création d'une règle, l'aperçu annonce « N opérations correspondent aussi à la règle X (catégorie Y) » quand elle créerait un conflit.
- « Virement interne ? » propose d'associer l'opération à son pendant sur un autre compte. Quand une opération ressemble à un virement mais qu'aucun autre compte n'a d'opération correspondante, une ligne explique quoi faire : importer le relevé de l'autre compte, ou, pour un compte sans relevé, lui donner un motif de dépôt dans Réglages.
- Le compteur à côté de l'onglet « À classer » indique combien d'opérations restent, tous mois et tous comptes confondus.
- Le compte des opérations listées (celles d'un groupe, les virements possibles, les conflits de règles) est précédé de la pastille de sa couleur.

## Catégories

![La page Catégories](img/categories.png)

L'arbre des catégories, avec pour chacune les règles, les opérations classées à la main et la moyenne mensuelle.

- **Créer, renommer, déplacer, supprimer** : ＋ ajoute une sous-catégorie, ✎ renomme ou change le parent, ✕ supprime. Créer une sous-catégorie sous une feuille déjà utilisée y descend ses règles et ses opérations. Supprimer la dernière sous-catégorie d'un groupe remonte ses règles et ses opérations sur le parent. Un nom ne peut pas contenir « / » entouré d'espaces, et deux catégories de premier niveau ne peuvent pas porter le même nom.
- **Fixer un objectif de budget** : « ＋ objectif » sur une feuille ou un groupe, un montant mensuel en euros. Un seul objectif par branche. Un objectif sur le groupe « Épargne » est l'objectif d'épargne mensuel (un plancher).
- **Règles** : déplier une feuille pour voir ses règles (ancre de revenu, opérations touchées), les modifier, les supprimer, ou « ＋ règle ». Une règle s'applique par défaut à « Tous les comptes » ; le champ compte la limite à un seul compte (pour deux comptes sur trois, créer deux règles). Une règle d'un compte l'emporte toujours sur une règle de tous les comptes : ce n'est pas un conflit, c'est la façon de classer le même libellé autrement selon le compte. Il n'y a pas d'autre priorité : si deux règles de catégories différentes du même niveau (deux règles de tous les comptes, ou deux règles du même compte) correspondent à la même opération, c'est un **conflit** (voir « À classer »). Une règle d'ancre de revenu limitée à un compte n'ouvre un mois que pour les crédits de ce compte. Enregistrer une règle qui crée un conflit affiche un avertissement, la règle est enregistrée quand même. Deux règles de la même catégorie ne sont jamais en conflit.
- **Déplacer des règles ou des opérations** : cocher, choisir la feuille cible. Une opération scindée apparaît sous ses deux catégories avec sa part (« scindée, sur N € ») ; la déplacer la met en entier dans la feuille cible et supprime le split. Une opération classée par règle ne se déplace pas seule : « Classer à part » la rend manuelle.
- **Recherche** : sur les noms, les motifs de règles et les libellés ou notes manuels (sans tenir compte des accents ni de la casse).
- **Voir une règle dans la page Règles** : chaque ligne de règle a un lien « voir dans Règles » qui ouvre la page Règles sur son motif.

## Règles

![La page Règles](img/regles.png)

Toutes les règles sur une seule page, pour les chercher, repérer une erreur et nettoyer. On n'y crée pas de règle : cela se fait dans « À classer » ou sous une catégorie, dans Catégories.

- **La liste** : une ligne par règle, triée par motif (les motifs qui se recouvrent, comme `EDF` et `EDF CLIENTS`, se suivent). Chaque ligne montre le motif, sa catégorie, son compte (« Tous » pour une règle de tous les comptes), ses problèmes éventuels, le nombre d'opérations et leur total. Ces nombres portent sur tous les mois. ▸ déplie les opérations de la règle.
- **Chercher, filtrer, trier** : la recherche porte sur le motif, la description et la catégorie (sans tenir compte des accents ni de la casse). Les filtres sont le compte (ses règles et celles de tous les comptes), la catégorie (un groupe prend tout ce qu'il contient) et le problème. « Trier par » propose le motif, la catégorie, le compte et le nombre d'opérations.
- **Les problèmes** : une règle peut en avoir plusieurs. Ils sont calculés à la demande, jamais enregistrés.
  - **Doublon** : même motif, même compte et même catégorie qu'une règle plus ancienne.
  - **Redondante** : une autre règle de la même catégorie, du même compte ou de tous les comptes, classe déjà tout ce qu'elle classe. Les deux règles se recouvrent : supprimer une règle d'un compte rend ses opérations aux règles de tous les comptes, ce qui peut créer un conflit.
  - **Conflit** : des opérations correspondent aussi à une règle d'une autre catégorie, au même niveau. Elles restent sans catégorie.
  - **Masquée** ou **en partie masquée** : une règle de tous les comptes perd des opérations (ou toutes) au profit d'une règle d'un compte.
  - **Inutilisée** : la règle ne classe aucune opération.
- **Comparer deux règles** : cliquer sur un problème qui nomme une autre règle réduit la liste à ces règles. La pastille « Comparaison » (✕) ramène la liste complète.
- **Changer la catégorie d'une règle** : choisir une autre feuille dans la ligne la déplace avec toutes ses opérations. « Annuler » (ou Alt+Z) la remet.
- **Modifier ou supprimer** : ✎ ouvre l'édition (motif, compte, description, ancre de revenu), ✕ supprime après confirmation. Enregistrer une règle qui crée un conflit affiche un avertissement, la règle est enregistrée quand même.

## Importer des relevés

![La page Importer](img/import.png)

- **Envoyer un relevé** : choisir le fichier CSV de la banque. Le compte est déduit du nom du fichier, qui doit contenir le nom du compte ou l'un de ses alias. Un fichier dont le compte est inconnu est refusé. La liste des comptes ne propose pas les comptes d'épargne externes (sans relevé).
- **Importer les nouveaux relevés** : prend en compte les fichiers déposés dans le dossier `inputs/`. Les opérations déjà connues sont ignorées, rien n'est supprimé. Un fichier est ignoré quand son nom ne contient aucun nom de compte reconnu (le motif `filename_pattern` d'un profil de `bank_profiles.toml` ne lit pas ce numéro), ou quand ce nom ne désigne aucun compte : le lien « Créer ce compte » ouvre alors Réglages avec ce code déjà saisi ; on peut aussi donner ce nom à un compte existant (nouveau code ou alias).
- Les relevés envoyés sont archivés dans `inputs/`. Les opérations antérieures à la date de départ sont écartées : celle de `settings.toml` (`start_date`, pour toute la comptabilité) ou celle du compte (voir Réglages), la plus tardive des deux.
- Au premier import d'un compte, si ses opérations commencent plus de 4 jours après l'ouverture du mois budgétaire (le versement du salaire qui l'ouvre), un avertissement orange le signale et propose la date du salaire suivant comme date de départ du compte : ce mois-là serait incomplet pour lui. L'avertissement n'empêche rien.
- La couverture par compte signale les trous entre deux relevés.

## Export

![La page Export](img/export.png)

Le rapport du foyer, pour quelqu'un qui ne connaît pas l'application, en PDF ou en page web pour téléphone. Le bouton « Exporter » de la page « Le mois » ouvre cette page avec le mois affiché déjà coché.

- **Mois à exporter** : une case par mois, avec des raccourcis (« Dernier mois clos », « 6 derniers mois clos », « Tous », « Aucun »). Par défaut, le dernier mois clos : le mois en cours n'est pas terminé, ses chiffres bougeront.
- **PDF** : « Ouvrir le rapport PDF » affiche le rapport (un rapport complet par mois choisi, des pages A4), puis « Enregistrer en PDF » : dans la fenêtre d'impression du navigateur, choisir « Enregistrer au format PDF » et décocher les en-têtes et pieds de page. Deux options : le détail des opérations dans « Détail par catégorie », et le diagramme des flux (une page paysage par mois).
- **Page web pour téléphone** : « Télécharger la page HTML » enregistre un fichier unique, lisible hors ligne sur un smartphone, à envoyer par mail ou messagerie ; « Aperçu » l'ouvre d'abord dans un nouvel onglet (si le navigateur bloque la fenêtre, autorisez les pop-up du site). Il commence par la réponse (« Il reste 447,57 € »), puis le détail : Revenus - Dépenses - Épargne = Reste face à la moyenne, où part l'argent par catégorie (un appui déplie les sous-catégories), les objectifs et le Reste mois par mois. Avec plusieurs mois, une liste déroulante en haut change de mois (sans JavaScript, les mois se suivent), et un bloc « Un mois moyen » en bas, commun à tous les mois, donne le mois moyen des 12 derniers mois complets (où part et d'où vient l'argent en moyenne, l'épargne). Le diagramme des flux n'y figure pas, il est illisible sur un petit écran. La case « Détail des opérations » est décochée par défaut : le fichier ne contient alors que des totaux par catégorie ; cochée, il liste les libellés de chaque opération, à réserver à quelqu'un de confiance.

Le rapport PDF montre, pour chaque mois, une synthèse (cartes, tendance, « Comment lire »), le détail du mois, le détail par catégorie et le diagramme des flux, puis une dernière page « Un mois moyen » (une seule, quel que soit le nombre de mois) : le mois moyen des 12 derniers mois complets, avec les dépenses par catégorie, les revenus par source et l'épargne. Elle est absente tant qu'aucun mois n'est complet. Ses Revenus et Dépenses sont **nets des remboursements** : ils peuvent être plus bas que ceux de la page « Le mois », mais le Reste est identique. Un montant notable est en gras rouge ou vert : au-dessus de son objectif, ou à la fois d'au moins 20 euros et 20 % d'écart avec sa moyenne. Pour le mois en cours, qui se remplit encore, seul un montant déjà au-dessus de son objectif ou de sa moyenne est signalé, jamais un montant plus bas. Une ligne ambre sous les cartes prévient quand des opérations du mois ne sont pas encore classées, et la synthèse explique les mois partiels qu'elle montre. Dans le détail par catégorie, chaque opération porte la pastille de son compte et, si elle est scindée, la mention « scindée, sur N € ».

## Réglages

![La page Réglages](img/settings.png)

- **Comptes** : la liste des comptes, avec ✎ pour modifier le libellé, les alias, le motif de dépôt, la date de départ et la couleur d'un compte, et un formulaire pour en ajouter un (un code déjà utilisé est refusé : modifiez alors le compte avec ✎). Le type ne change plus après la création. Le code peut changer : l'ancien devient un alias du compte, ses opérations et ses règles le suivent. Un relevé est rattaché à un compte par son nom de fichier : le code, le libellé ou un alias (par exemple le numéro de compte de la banque) doit s'y retrouver. Un nom ne peut désigner qu'un seul compte. La date de départ (comptes courants) écarte à l'import les opérations valorisées avant elle ; choisissez la date du salaire qui ouvre le premier mois du compte. Modifier cette date ne retire pas les lignes déjà importées : reconstruisez la base (`reset_db.py`). La couleur se choisit parmi huit pastilles ; sans choix (« Par défaut »), le compte prend une couleur selon sa position dans la liste, donc deux comptes peuvent partager la même. Enregistrer un compte relit les relevés de `inputs/` (un nouveau nom peut désigner un relevé ignoré jusque-là, le message donne le nombre d'opérations importées) et recalcule les virements, car les noms des comptes servent à les reconnaître.
- **Virements internes** : les débuts de libellé qui signalent un virement (par défaut `VIR`). `*` accepte n'importe quel libellé.
- **Virements manuels** : les opérations appariées à la main, par paires, avec « Auto » pour rendre la main à la détection.
- **Sauvegarde** : « Enregistrer la configuration » écrit les comptes, catégories, règles et décisions manuelles dans `config/`, pour pouvoir reconstruire la base. « Exporter les opérations en CSV » écrit, à part, les opérations de la base en relevés réimportables (un fichier par compte) dans le sous-dossier `inputs/` d'un nouveau dossier daté de `backups/`. Elle ne touche jamais à `inputs/`, et ne contient que les opérations postérieures aux dates de début : ce n'est pas une copie de `inputs/`. Pour regrouper vos relevés en un seul jeu de fichiers, copiez ceux de l'export dans `inputs/` : réimportés, ils ne créent aucun doublon. Gardez pourtant les relevés d'origine, qui contiennent aussi les opérations plus anciennes que les dates de début.
- **Dossier de données** : l'emplacement de la base, de la configuration (`config/`), des relevés (`inputs/`) et des sauvegardes (`backups/`). Changer de dossier ne déplace rien : copiez d'abord vos fichiers dans le nouveau. Quand le dossier est imposé par la variable d'environnement `COMPTA_DATA_DIR`, il s'affiche en lecture seule.

### Sauvegardes et reconstruction

Les opérations viennent toujours de `inputs/`. Une copie complète de l'état = « Enregistrer la configuration » + les fichiers de `inputs/`. Si `inputs/` est perdu, l'export des opérations sert de filet : lancez `reset_db.py` avec la variable `COMPTA_INPUTS_DIR` pointant sur le dossier `backups/<date>/inputs/` pour reconstruire la base depuis ces fichiers. La reconstruction d'une base se fait en ligne de commande (`reset_db.py`) : voir le README à la racine du dépôt.

## Installer l'application sur une tablette

L'application peut s'installer sur une tablette (testée sur un iPad, iPadOS 27) pour consulter et modifier les comptes sans le PC. Elle s'installe comme une application web : aucun compte Apple, aucun magasin d'applications, rien ne passe par internet. Tout se passe sur le réseau de la maison.

Ce que la tablette fait et ne fait pas :

- Elle montre les pages de l'application, à l'horizontale, et les modifications s'y font comme sur le PC (classer, règles, catégories, objectifs, comptes, virements) : chaque modification est enregistrée sur la tablette avant que l'application réponde. Quatre choses sont grisées : « Importer » (il n'y a pas de dossier de relevés sur la tablette), « Export » (les rapports servent à lire les comptes sur une tablette ou un téléphone), « Exporter CSV » de la page Transactions et les boutons de « Sauvegarde » de Réglages (ils écrivent dans des dossiers du PC). Dans « À classer », les raccourcis demandent un clavier ; sans clavier, chaque action se fait avec les boutons à l'écran.
- Elle a sa propre **copie** de la base du PC. Le PC et la tablette ne se synchronisent pas : dès que vous modifiez l'un des deux, les deux bases diffèrent. Ce que vous faites sur la tablette ne revient pas sur le PC, et recharger la tablette (voir plus bas) **remplace** sa base, avec ses modifications. **Il n'y a pas encore de sauvegarde de la base de la tablette** : ne modifiez pas vos vraies données sur la tablette avant que cette fonction existe.
- Une fois installée, elle s'ouvre sans réseau et sans le PC. Le PC n'est nécessaire que pour installer, pour mettre à jour l'application et pour recharger la base.

### Préparer le PC

Ces étapes se font une fois, dans Git Bash et PowerShell, à la racine du dépôt. `<adresse>` est l'adresse du PC qui sert l'application sur le réseau de la maison (`ipconfig`, adresse IPv4). **Réservez cette adresse pour le PC sur la box** : l'application installée et sa base appartiennent à cette adresse, et une adresse qui change donne une application vide.

1. Construisez l'application pour la tablette : `npm run build:tablet --prefix frontend`. La dernière ligne doit être `no private data in out ...` (la construction vérifie qu'aucune donnée privée n'est dans les fichiers servis). La première construction a besoin d'internet, pour télécharger les composants de Python.
2. Fabriquez les certificats, dans un dossier **en dehors du dépôt** : `bash tablet/make-certificates.sh "$HOME/compta-tablette/tls" <adresse>`. Le navigateur de la tablette n'ouvre en HTTPS que ce qu'un certificat reconnu garantit, et la base ne se garde que sur une page HTTPS : le script fabrique donc un certificat racine privé (que la tablette devra reconnaître, une fois) et un certificat pour le serveur, valables 820 jours. Après ce délai, refaites cette étape et réinstallez le certificat racine sur la tablette.
3. Démarrez le serveur : `node tablet/serve.mjs "$HOME/compta-tablette/tls"`. Si Windows demande d'autoriser Node sur les réseaux privés, acceptez. Laissez la fenêtre ouverte tant que la tablette installe ou met à jour l'application. Il sert l'application sur `https://<adresse>:8443/` et le certificat racine sur `http://<adresse>:8444/racine.crt`.

Si le PC de développement ne permet pas d'autoriser Node dans le pare-feu, copiez le dossier `frontend/out` (ou le dépôt) sur un autre PC de la maison et lancez le serveur là.

### Installer sur la tablette

La tablette est sur le même réseau Wi-Fi que le PC, qui sert l'application.

1. Dans Safari, ouvrez `http://<adresse>:8444/racine.crt` et autorisez le téléchargement du profil. Dans Réglages, ouvrez le profil téléchargé et installez-le. Puis, dans Réglages > Général > Informations > Réglages des certificats de confiance, activez `compta-maison, racine locale`.
2. Dans Safari, ouvrez `https://<adresse>:8443/`. Aucun avertissement de certificat ne doit apparaître. « Démarrage de l'application... » s'affiche quelques secondes, puis « Charger la base de données » (la base se charge à l'étape suivante).
3. Touchez le bouton Partager, puis « Sur l'écran d'accueil ». Ouvrez l'application **depuis cette icône** : elle s'ouvre en plein écran, sans barre de Safari. L'application installée a son propre espace de stockage, distinct de celui de l'onglet Safari : la base se charge dans l'application installée, pas dans l'onglet.
4. Laissez l'application ouverte, au premier plan, deux minutes : elle télécharge alors tous ses fichiers pour s'ouvrir ensuite sans réseau (environ 20 Mo). La page « Diagnostic de la tablette » (Réglages > « Base de la tablette ») doit dire `Service worker : actif`.

### Charger la base

Ces étapes se font avec **vos vraies données** : suivez-les dans l'ordre. Le minimum de protection :

- La tablette a un **code de verrouillage**.
- Dans Réglages > Safari > Téléchargements, le dossier est « Sur mon iPad », **pas iCloud Drive** : avec iCloud Drive, le fichier quitterait la tablette.
- Le fichier ne passe jamais par un courriel, un dossier partagé dans le nuage ou une messagerie : seulement le réseau de la maison (ou une clé USB pour aller jusqu'au PC qui sert l'application).
- L'application de la tablette et la base doivent venir de **la même version** : la tablette refuse une base dont la structure diffère de celle de l'application installée. Construisez donc l'application pour la tablette (étape 1 plus haut) depuis la même version du dépôt que l'application du PC dont vous copiez la base.

Puis :

1. **Arrêtez l'application du PC** (`./dev.ps1` : Ctrl+C), pour que rien n'écrive dans la base pendant la copie.
2. Copiez le seul fichier `compta.db` du dossier de données (voir « Réglages > Dossier de données ») dans un dossier en dehors du dépôt, par exemple `$HOME/compta-tablette/`. Ne copiez pas `config/`, `inputs/` ni `backups/` : ils restent sur le PC.
3. Redémarrez le serveur en lui donnant le fichier à offrir : `node tablet/serve.mjs "$HOME/compta-tablette/tls" --offer "$HOME/compta-tablette/compta.db"`. La dernière ligne affichée est l'adresse du fichier offert.
4. Sur la tablette, dans Safari, ouvrez `https://<adresse>:8443/fichier/compta.db` et acceptez le téléchargement. Vérifiez dans l'app Fichiers que le fichier est sous « Sur mon iPad > Téléchargements ».
5. Ouvrez l'application depuis son icône. Sur l'écran « Charger la base de données » (ou, si une base est déjà là, dans Réglages > « Base de la tablette », qui demande confirmation avant de remplacer), choisissez `compta.db`. La page se recharge sur « Le mois ». Si l'application répond par un refus (fichier qui n'est pas une base SQLite, autre version), le message est en français et rien n'est enregistré.
6. Comparez les quatre cartes d'un mois de « Le mois » (Revenus, Dépenses, Épargne, Reste) avec celles du PC : elles doivent être égales.
7. **Nettoyez** : dans Fichiers, supprimez `compta.db` de « Sur mon iPad », puis videz « Supprimés récemment » (Fichiers y garde un fichier supprimé 30 jours). La seule copie sur la tablette est alors celle de l'application. Sur le PC, arrêtez le serveur, supprimez la copie de `compta.db` (et celle de la clé USB), puis relancez le serveur sans `--offer` et l'application du PC.

Pour rafraîchir la tablette plus tard (de nouvelles opérations sur le PC), recommencez cette section depuis l'étape 1. Cela remplace la base de la tablette, modifications comprises.

### Ce que la protection ne couvre pas

L'application n'a pas de verrou propre : celui qui tient la tablette **déverrouillée** voit tout. Les fichiers de l'application sont chiffrés par iPadOS tant que la tablette est éteinte ou vient de redémarrer, mais pas contre quelqu'un qui passe l'écran de verrouillage. L'application ne propose aucune fonction qui rend le fichier. On ne sait pas si une sauvegarde de la tablette contient la base de l'application.

### Mettre à jour l'application

Après une nouvelle construction (étape 1 de « Préparer le PC ») et le serveur démarré, ouvrez l'application sur la tablette pour qu'elle télécharge la nouvelle version. Un bandeau en haut de l'écran annonce qu'elle est prête. Elle n'est utilisée qu'après avoir **fermé l'application de force** (la faire glisser hors du sélecteur d'applications) et l'avoir rouverte : une application seulement en veille compte comme ouverte. La base n'est pas touchée par une mise à jour.

### En cas de problème

Réglages > « Base de la tablette » > « Diagnostic de la tablette » montre l'état de l'application, de la base et du stockage, avec « Copier le rapport » pour le coller dans une note. Si l'application affiche une page blanche hors ligne, mettez la tablette en ligne, ouvrez cette page et appuyez sur « Retirer ou remettre le service worker » : l'application interroge alors le PC à chaque ouverture, comme avant.

## Aide

Cette page est le guide. Les liens « ? » à côté des titres y renvoient. Le guide se lit aussi sur GitHub, dans `docs/guide.md`.
