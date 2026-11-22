"use client";

import { useState } from "react";
import { errorMessage } from "@/lib/api";
import { loadDatabase } from "@/lib/tablet/workerTransport";

/** File picker that puts a `compta.db` copied from the PC on the tablet, then reloads the app on
 *  it. `replacing`: the tablet already has a database, so ask before dropping it. */
export default function DatabaseLoader({ replacing }: { replacing: boolean }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onPick(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = ""; // choosing the same file again must fire a new change
    if (!file) return;
    if (
      replacing &&
      !confirm(
        "Remplacer la base de la tablette par ce fichier ? Les données actuellement sur la tablette seront perdues. Le PC n'est pas touché.",
      )
    ) {
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await loadDatabase(file);
      window.location.reload();
    } catch (err) {
      setError(errorMessage(err));
      setBusy(false);
    }
  }

  return (
    <div className="space-y-2">
      <input type="file" aria-label="Fichier de base de données" onChange={onPick} disabled={busy} className="block text-sm" />
      {busy && <p className="text-sm text-zinc-600">Vérification et enregistrement de la base...</p>}
      {error && (
        <p role="alert" className="text-sm text-red-700">
          {error}
        </p>
      )}
    </div>
  );
}
