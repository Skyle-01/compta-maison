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

/** The whole report as plain text, to paste into a note or a message. */
export function reportText(date: string, sections: DiagnosticSection[]): string {
  const blocks = sections.map(
    (section) => `${section.title}\n` + section.lines.map(([label, value]) => `  ${label} : ${value}`).join("\n"),
  );
  return [`Diagnostic compta-maison - ${date}`, ...blocks].join("\n\n") + "\n";
}
