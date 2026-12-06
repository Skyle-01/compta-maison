/** The navigation, in display order: pages to look at, to work on, to configure. */
export const NAV_GROUPS = [
  {
    label: "Analyser",
    items: [
      { href: "/", label: "Le mois" },
      { href: "/budget", label: "Budget" },
      { href: "/statistiques", label: "Statistiques" },
    ],
  },
  {
    label: "Traiter",
    items: [
      { href: "/transactions", label: "Transactions" },
      { href: "/a-classer", label: "À classer" },
      { href: "/categories", label: "Catégories" },
      { href: "/regles", label: "Règles" },
      { href: "/import", label: "Importer" },
    ],
  },
  {
    label: "Configurer",
    items: [
      { href: "/export", label: "Export" },
      { href: "/settings", label: "Réglages" },
      { href: "/aide", label: "Aide" },
    ],
  },
] as const;

/** Pages shown greyed out, not clickable, in the tablet build: Import has no route there (no statement
 *  folder), and the reports of Export are what one sends to a tablet or a phone, so they are useless on it. */
export const TABLET_GREYED: readonly string[] = ["/import", "/export"];

/** Every page, flat (shared with the guide's coverage test). */
export const NAV: { href: string; label: string }[] = NAV_GROUPS.flatMap((g) => [...g.items]);
