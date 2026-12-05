// Text of the tablet's diagnostics page. The iPad has no console the owner can read, so every
// number has to be on the screen, and copyable as plain text.

export type DiagnosticSection = { title: string; lines: [label: string, value: string][] };

const ONE_DECIMAL = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 1 });

// The start-up steps the Worker reports (tablet/worker.mjs), in the order they happen.
const STEP_LABELS: [step: string, label: string][] = [
  ["pyodide", "Pyodide chargé"],
  ["packages", "Paquets installés"],
  ["files", "Fichiers du backend copiés"],
  ["check", "Base vérifiée"],
  ["backend", "Backend prêt"],
];

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} o`;
  if (bytes < 1024 * 1024) return `${ONE_DECIMAL.format(bytes / 1024)} Ko`;
  return `${ONE_DECIMAL.format(bytes / (1024 * 1024))} Mo`;
}

export function formatSeconds(ms: number): string {
  return `${ONE_DECIMAL.format(ms / 1000)} s`;
}

/** The Worker's start-up as lines: each step with the time since the Worker started (cumulated),
 *  the downloads it had to try again, and the time since the page was opened. */
export function timingLines(timings: Record<string, number> | null, readyAfterMs: number | null): [string, string][] {
  if (!timings) return [["Démarrage", "pas terminé"]];
  const lines: [string, string][] = STEP_LABELS.filter(([step]) => step in timings).map(([step, label]) => [
    label,
    formatSeconds(timings[step]),
  ]);
  lines.push(["Téléchargements relancés", String(timings.retries ?? 0)]);
  if (readyAfterMs !== null) lines.push(["Prêt après l'ouverture de la page", formatSeconds(readyAfterMs)]);
  return lines;
}

export type StoredCache = { name: string; files: number };

/** What the page could read about the offline service worker. */
export type ServiceWorkerState =
  | { supported: false }
  | {
      supported: true;
      /** Removed by the owner from the diagnostics page: it is not registered again at page loads. */
      disabled: boolean;
      active: boolean;
      installing: boolean;
      /** A newer build is installed and waits for the app to be closed and opened again. */
      waiting: boolean;
      /** Does it answer this page's requests? */
      controlling: boolean;
      /** One cache per build the browser still holds, with its number of files. */
      caches: StoredCache[];
      lastError: string | null;
    };

export function serviceWorkerLines(state: ServiceWorkerState): [string, string][] {
  if (!state.supported) return [["Service worker", "non pris en charge par ce navigateur"]];
  const status = state.disabled
    ? "retiré à la main"
    : state.waiting
      ? "actif, une nouvelle version attend la prochaine ouverture"
      : state.active
        ? "actif"
        : state.installing
          ? "installation en cours"
          : "aucun";
  const caches: [string, string][] = state.caches.length
    ? state.caches.map((cache) => ["Cache", `${cache.name} : ${cache.files} fichiers`])
    : [["Cache", "aucun"]];
  return [
    ["Service worker", status],
    ["Répond à cette page", state.controlling ? "oui" : "non"],
    ...caches,
    ["Dernière erreur", state.lastError ?? "aucune"],
  ];
}

/** The whole report as plain text, to paste into a note or a message. */
export function reportText(date: string, sections: DiagnosticSection[]): string {
  const blocks = sections.map(
    (section) => `${section.title}\n` + section.lines.map(([label, value]) => `  ${label} : ${value}`).join("\n"),
  );
  return [`Diagnostic compta-maison - ${date}`, ...blocks].join("\n\n") + "\n";
}
