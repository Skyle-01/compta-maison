"use client";

import Link from "next/link";
import DatabaseLoader from "@/components/DatabaseLoader";
import { IS_TABLET } from "@/lib/tablet/target";

/** Réglages section of the tablet build: replaces the tablet's database by a newer copy of the PC's. */
export default function TabletDatabaseSection() {
  if (!IS_TABLET) return null;
  return (
    <section id="dossier-donnees" className="scroll-mt-16 space-y-3">
      <h2 className="text-base font-semibold">Base de la tablette</h2>
      <p className="text-sm text-zinc-500">
        La tablette a sa propre copie de la base du PC, que vous pouvez modifier ici sans toucher au PC. Pour la remplacer par une copie à jour, copiez de nouveau{" "}
        <code className="rounded bg-zinc-100 px-1 text-zinc-700">compta.db</code> depuis le PC (application arrêtée) et
        choisissez-le ici : la base actuelle de la tablette, avec ses modifications, est remplacée.
      </p>
      <DatabaseLoader replacing />
      <p>
        <Link href="/diagnostic" className="text-sm text-zinc-600 underline hover:text-zinc-900">
          Diagnostic de la tablette
        </Link>
      </p>
    </section>
  );
}
