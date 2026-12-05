"use client";

import { useCallback, useEffect, useState } from "react";
import { errorMessage } from "@/lib/api";
import { type DiagnosticSection, formatBytes, reportText, serviceWorkerLines, timingLines } from "@/lib/tablet/diagnostics";
import { serviceWorkerState, toggleServiceWorker } from "@/lib/tablet/serviceWorker";
import { IS_TABLET } from "@/lib/tablet/target";
import { databaseStatus, workerDiagnostics } from "@/lib/tablet/workerTransport";

const yesNo = (value: boolean) => (value ? "oui" : "non");

// `entries()` of an OPFS folder is typed in TypeScript's "dom.asynciterable" library, which this
// project does not load.
type ListableDirectory = { entries(): AsyncIterable<[string, FileSystemHandle]> };

/** The files the app keeps on the tablet, with their sizes (never their content). */
async function storedFiles(): Promise<[string, string][]> {
  const dir = (await navigator.storage.getDirectory()) as unknown as ListableDirectory;
  const lines: [string, string][] = [];
  for await (const [name, handle] of dir.entries()) {
    const size = handle.kind === "file" ? formatBytes((await (handle as FileSystemFileHandle).getFile()).size) : "dossier";
    lines.push([name, size]);
  }
  return lines.length ? lines.sort() : [["Fichiers", "aucun"]];
}

/** One section whose reading failed still shows, with the reason. */
async function section(title: string, read: () => Promise<[string, string][]>): Promise<DiagnosticSection> {
  try {
    return { title, lines: await read() };
  } catch (e) {
    return { title, lines: [["Lecture impossible", errorMessage(e)]] };
  }
}

const DATABASE_TITLE = "Base de données";
const STARTING: DiagnosticSection = { title: DATABASE_TITLE, lines: [["État", "démarrage du backend en cours"]] };

/** Asking for the database is what starts the Worker; the answer comes once it has started. */
function readDatabase(): Promise<DiagnosticSection> {
  return section(DATABASE_TITLE, async () => {
    const status = await databaseStatus();
    return [
      ["Chargée", yesNo(status.loaded)],
      ["Problème", status.problem ?? "aucun"],
    ];
  });
}

async function gather(database: DiagnosticSection): Promise<DiagnosticSection[]> {
  const worker = workerDiagnostics();
  return [
    {
      title: "Système",
      lines: [
        ["Navigateur", navigator.userAgent],
        ["Ouverte depuis l'icône de l'écran d'accueil", yesNo(matchMedia("(display-mode: standalone)").matches)],
        ["Écran", `${screen.width} x ${screen.height}`],
        ["Fenêtre", `${innerWidth} x ${innerHeight}`],
        ["Densité de pixels", String(devicePixelRatio)],
        ["Contexte sécurisé (HTTPS)", yesNo(isSecureContext)],
        ["Isolation entre origines", yesNo(crossOriginIsolated)],
        ["En ligne", yesNo(navigator.onLine)],
      ],
    },
    {
      title: "Démarrage du backend",
      lines: [...timingLines(worker.timings, worker.readyAfterMs), ["Dernière erreur", worker.lastError ?? "aucune"]],
    },
    database,
    await section("Stockage", async () => {
      const estimate = await navigator.storage.estimate();
      return [
        ["Utilisé", formatBytes(estimate.usage ?? 0)],
        ["Disponible pour l'application", formatBytes(estimate.quota ?? 0)],
        ["Stockage persistant accordé", yesNo(await navigator.storage.persisted())],
      ];
    }),
    await section("Service worker (ouverture hors ligne)", async () => serviceWorkerLines(await serviceWorkerState())),
    await section("Fichiers de l'application sur la tablette", storedFiles),
  ];
}

/** Tablet build only, not in the navigation: everything the owner must be able to read on the
 *  tablet's own screen (there is no console there), with a copy of it as text. It changes nothing
 *  and shows no content of the database. */
export default function DiagnosticPage() {
  const [report, setReport] = useState<{ date: string; sections: DiagnosticSection[] } | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    const show = async (database: DiagnosticSection) => {
      const sections = await gather(database);
      setReport({ date: new Date().toLocaleString("fr-FR", { dateStyle: "long", timeStyle: "medium" }), sections });
    };
    // The system and the storage show at once: the backend may take seconds, or never start.
    await show(STARTING);
    await show(await readDatabase());
  }, []);

  useEffect(() => {
    if (IS_TABLET) void refresh();
  }, [refresh]);

  if (!IS_TABLET) return <p className="text-sm text-zinc-600">Cette page ne sert que dans la version tablette.</p>;

  async function copy() {
    if (!report) return;
    try {
      await navigator.clipboard.writeText(reportText(report.date, report.sections));
      setMessage("Rapport copié.");
    } catch {
      setMessage("La copie a échoué : sélectionnez le texte ci-dessous à la main.");
    }
  }

  async function askPersistence() {
    const granted = await navigator.storage.persist();
    setMessage(granted ? "Stockage persistant accordé." : "Stockage persistant refusé par le navigateur.");
    await refresh();
  }

  // The way out of a faulty service worker: it removes it with its caches (the database is not
  // touched), or puts it back.
  async function toggleOffline() {
    const disabled = await toggleServiceWorker();
    setMessage(
      disabled
        ? "Service worker retiré : l'application demandera le PC à chaque ouverture."
        : "Service worker remis : il s'installe, rechargez la page ensuite.",
    );
    await refresh();
  }

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-semibold">Diagnostic de la tablette</h1>
      <div className="flex flex-wrap items-center gap-3">
        <button type="button" className="btn-primary" onClick={copy} disabled={!report}>
          Copier le rapport
        </button>
        <button type="button" className="btn-secondary" onClick={() => window.location.reload()}>
          Recharger
        </button>
        <button type="button" className="btn-secondary" onClick={askPersistence}>
          Demander le stockage persistant
        </button>
        <button type="button" className="btn-secondary" onClick={toggleOffline}>
          Retirer ou remettre le service worker
        </button>
        {message && (
          <p role="status" className="text-sm text-zinc-600">
            {message}
          </p>
        )}
      </div>
      {report ? (
        <pre className="whitespace-pre-wrap break-words rounded border border-zinc-200 bg-white p-4 text-sm text-zinc-700 select-text">
          {reportText(report.date, report.sections)}
        </pre>
      ) : (
        <p className="text-sm text-zinc-600">Lecture en cours...</p>
      )}
    </div>
  );
}
