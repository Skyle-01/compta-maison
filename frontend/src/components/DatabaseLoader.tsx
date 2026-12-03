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
    const input = e.target;
    const file = input.files?.[0];
    if (!file) return;
    setBusy(true);
    setError(null);
    // Read the file before anything else: Safari stops giving a picked file about a minute
    // after the choice, and the confirmation below can wait longer than that.
    let bytes: Uint8Array;
    try {
      bytes = new Uint8Array(await file.arrayBuffer());
    } catch {
      setError("Le fichier n'a pas pu être lu. Choisissez-le de nouveau.");
      setBusy(false);
      return;
    } finally {
      input.value = ""; // choosing the same file again must fire a new change
    }
    try {
      if (
        replacing &&
        !confirm(
          "Remplacer la base de la tablette par ce fichier ? Les données actuellement sur la tablette seront perdues. Le PC n'est pas touché.",
        )
      ) {
        setBusy(false);
        return;
      }
      await loadDatabase(bytes);
      // Ask the browser to keep the database when storage runs short. It may refuse: the
      // diagnostics page shows the answer, and the PC keeps the reference copy either way.
      await navigator.storage?.persist?.().catch(() => false);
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
