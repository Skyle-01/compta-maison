"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import DatabaseLoader from "@/components/DatabaseLoader";
import { IS_TABLET } from "@/lib/tablet/target";
import { databaseStatus, type DatabaseStatus } from "@/lib/tablet/workerTransport";

const SHOW_PAGES: DatabaseStatus = { loaded: true, problem: null };
const DIAGNOSTICS_PATH = "/diagnostic";

/** Tablet build only: shows the pages once a usable database is loaded on the tablet, else the
 *  screen that loads one (the pages would only print errors). On the web target it renders the
 *  pages at once and never asks. If the worker cannot start, the pages are shown: each reports it. */
export default function TabletDatabaseGate({ children }: { children: React.ReactNode }) {
  // undefined = not answered yet (the answer comes once the backend has started).
  const [status, setStatus] = useState<DatabaseStatus | undefined>(IS_TABLET ? undefined : SHOW_PAGES);
  const pathname = usePathname();

  useEffect(() => {
    if (!IS_TABLET) return;
    databaseStatus()
      .then(setStatus)
      .catch(() => setStatus(SHOW_PAGES));
  }, []);

  // The diagnostics page must open whatever the state of the database and of the Worker.
  if (pathname === DIAGNOSTICS_PATH) return <>{children}</>;
  if (status === undefined) return <p className="text-sm text-zinc-600">Démarrage de l&apos;application...</p>;
  if (status.loaded) return <>{children}</>;
  return (
    <div className="mx-auto max-w-2xl space-y-4 py-8">
      <h1 className="text-xl font-semibold">Charger la base de données</h1>
      {status.problem ? (
        <p role="alert" className="text-sm text-red-700">
          La base enregistrée sur cette tablette ne peut pas être utilisée. {status.problem}
        </p>
      ) : (
        <p className="text-sm text-zinc-600">Cette tablette ne contient pas encore de base.</p>
      )}
      <p className="text-sm text-zinc-600">
        Arrêtez l&apos;application sur le PC, copiez le fichier{" "}
        <code className="rounded bg-zinc-100 px-1 text-zinc-700">compta.db</code> de son dossier de données, puis choisissez-le
        ici. La tablette garde ensuite sa propre copie : ce que vous y modifiez ne revient pas sur le PC.
      </p>
      <DatabaseLoader replacing={false} />
      <p>
        <Link href={DIAGNOSTICS_PATH} className="text-sm text-zinc-600 underline hover:text-zinc-900">
          Diagnostic de la tablette
        </Link>
      </p>
    </div>
  );
}
