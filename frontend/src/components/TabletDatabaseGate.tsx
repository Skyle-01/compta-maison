"use client";

import { useEffect, useState } from "react";
import DatabaseLoader from "@/components/DatabaseLoader";
import { IS_TABLET } from "@/lib/tablet/target";
import { hasDatabase } from "@/lib/tablet/workerTransport";

/** Tablet build only: shows the pages once a database is loaded on the tablet, else the screen
 *  that loads one (the pages would only print errors). On the web target it renders the pages at
 *  once and never asks. If the worker cannot start, the pages are shown: each reports it. */
export default function TabletDatabaseGate({ children }: { children: React.ReactNode }) {
  // undefined = not asked yet.
  const [loaded, setLoaded] = useState<boolean | undefined>(IS_TABLET ? undefined : true);

  useEffect(() => {
    if (!IS_TABLET) return;
    hasDatabase()
      .then(setLoaded)
      .catch(() => setLoaded(true));
  }, []);

  if (loaded === undefined) return null;
  if (loaded) return <>{children}</>;
  return (
    <div className="mx-auto max-w-2xl space-y-4 py-8">
      <h1 className="text-xl font-semibold">Charger la base de données</h1>
      <p className="text-sm text-zinc-600">
        Cette tablette ne contient pas encore de base. Arrêtez l&apos;application sur le PC, copiez le fichier{" "}
        <code className="rounded bg-zinc-100 px-1 text-zinc-700">compta.db</code> de son dossier de données, puis choisissez-le
        ici. Le PC reste la référence : la tablette sert à consulter une copie.
      </p>
      <DatabaseLoader replacing={false} />
    </div>
  );
}
