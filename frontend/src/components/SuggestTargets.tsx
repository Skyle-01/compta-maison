"use client";

import { useEffect, useMemo, useState } from "react";
import { ALL_MONTHS, api, type AveragePeriod, type Category, type CategoryAverages, errorMessage, formatEuro } from "@/lib/api";
import { periodSummary } from "@/lib/averages";
import {
  DEFAULT_SAVINGS_PERCENT,
  parsePercent,
  SAVINGS_GROUP,
  suggestTargets,
  TARGET_STEP,
} from "@/lib/budgetSuggest";

const PERIODS: { value: AveragePeriod; label: string }[] = [
  { value: "3", label: "3 derniers mois" },
  { value: "6", label: "6 derniers mois" },
  { value: "12", label: "12 derniers mois" },
];

/** « Proposer des objectifs »: from the average income and spending of the complete months, a share
 *  of the income put aside and the rest spread over the top-level groups in proportion to their
 *  average spending. A proposal the owner ticks and saves; the targets already set are kept unless
 *  their line is ticked. `onApplied` lets the page reload its own figures. */
export default function SuggestTargets({
  initialOpen,
  onApplied,
}: {
  initialOpen: boolean;
  onApplied: () => void;
}) {
  const [open, setOpen] = useState(initialOpen);
  const [period, setPeriod] = useState<AveragePeriod>("6");
  const [percentText, setPercentText] = useState(String(DEFAULT_SAVINGS_PERCENT));
  const [data, setData] = useState<{ avg: CategoryAverages; categories: Category[] } | null>(null);
  // Ids whose checkbox was flipped from its default (a new proposal ticked, a kept target not).
  const [flipped, setFlipped] = useState<Set<number>>(new Set());
  const [version, setVersion] = useState(0); // bumped after a save to reload the targets
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!open) return;
    let stale = false; // a slower answer for a previous choice must not overwrite this one
    Promise.all([api.averages(period, ALL_MONTHS), api.listCategories()])
      .then(([avg, categories]) => {
        if (stale) return;
        setData({ avg, categories });
        setError(null);
      })
      .catch((e) => {
        if (!stale) setError(errorMessage(e));
      });
    return () => {
      stale = true;
    };
  }, [open, period, version]);

  const percent = parsePercent(percentText);
  const suggestion = useMemo(() => {
    if (!data || percent === null) return null;
    // Only a flipped kept target changes the sharing: it joins it.
    const replace = new Set(
      data.categories.filter((c) => c.parent_id == null && c.budget_target != null && flipped.has(c.id)).map((c) => c.id),
    );
    return suggestTargets(data.avg, data.categories, percent, replace);
  }, [data, percent, flipped]);

  const isChecked = (id: number, kind: "new" | "own" | "branch") =>
    kind === "own" ? flipped.has(id) : kind === "new" && !flipped.has(id);
  const flip = (id: number) =>
    setFlipped((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });

  const lines = suggestion
    ? [...(suggestion.savingsRow ? [{ ...suggestion.savingsRow, name: SAVINGS_GROUP }] : []), ...suggestion.rows]
    : [];
  const toSave = lines.filter((l) => l.proposed !== null && isChecked(l.id, l.kind));

  async function save() {
    setBusy(true);
    setError(null);
    setMessage(null);
    let saved = 0;
    try {
      for (const line of toSave) {
        try {
          await api.setCategoryTarget(line.id, line.proposed);
        } catch (e) {
          throw new Error(`« ${line.name} » : ${errorMessage(e)}`);
        }
        saved += 1;
      }
      setMessage(`${saved} ${saved > 1 ? "objectifs enregistrés" : "objectif enregistré"}.`);
    } catch (e) {
      setError(`${errorMessage(e)}${saved > 0 ? ` (${saved} déjà enregistré${saved > 1 ? "s" : ""})` : ""}`);
    } finally {
      setBusy(false);
      setFlipped(new Set());
      setVersion((v) => v + 1);
      onApplied();
    }
  }

  let body;
  if (!data) {
    body = error ? <p className="text-sm text-red-700">{error}</p> : <p className="text-sm text-zinc-500">Chargement…</p>;
  } else if (data.avg.months === 0) {
    body = <p className="text-sm text-zinc-500">Pas encore de mois complet : les propositions commenceront après le mois en cours.</p>;
  } else {
    body = (
      <>
        <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm text-zinc-700">
          <label className="flex items-center gap-1.5">
            Épargner
            <input
              inputMode="decimal"
              value={percentText}
              onChange={(e) => setPercentText(e.target.value)}
              aria-label="Part du revenu épargnée, en pourcentage"
              className="w-16 rounded border border-zinc-300 px-2 py-1 text-right text-sm"
            />
            % du revenu
          </label>
          <label className="flex items-center gap-1.5">
            Moyennes sur
            <select
              className="rounded border border-zinc-300 bg-white px-2 py-1.5 text-sm"
              value={period}
              onChange={(e) => setPeriod(e.target.value as AveragePeriod)}
            >
              {PERIODS.map((p) => (
                <option key={p.value} value={p.value}>
                  {p.label}
                </option>
              ))}
            </select>
          </label>
        </div>
        <p className="mt-1 text-xs text-zinc-500">{periodSummary(data.avg, period)}</p>

        {percent === null || !suggestion ? (
          <p className="mt-3 text-sm text-red-700">Saisissez un pourcentage entre 0 et 100.</p>
        ) : (
          <>
            <p className="mt-3 text-sm text-zinc-700">
              Revenu moyen <span className="tabular-nums">{formatEuro(suggestion.income)}</span> − épargne{" "}
              <span className="tabular-nums">{formatEuro(suggestion.savings)}</span>
              {suggestion.kept > 0 && (
                <>
                  {" "}
                  − objectifs gardés <span className="tabular-nums">{formatEuro(suggestion.kept)}</span>
                </>
              )}{" "}
              = <span className="font-medium tabular-nums">{formatEuro(suggestion.remainder)}</span> à répartir
            </p>
            {suggestion.remainder <= 0 ? (
              <p className="mt-1 text-sm text-red-700">
                Le revenu moyen ne couvre pas l&apos;épargne et les objectifs gardés : aucun objectif n&apos;est proposé.
              </p>
            ) : (
              suggestion.ratio < 1 && (
                <p className="mt-1 text-sm text-amber-700">
                  Les dépenses moyennes dépassent ce montant : chaque proposition est ramenée à{" "}
                  {Math.round(suggestion.ratio * 100)} % de la dépense moyenne.
                </p>
              )
            )}

            <table className="mt-3 w-full text-sm">
              <thead>
                <tr className="border-b border-zinc-200 text-xs text-zinc-500">
                  <th className="w-8 py-1" />
                  <th className="py-1 text-left font-normal">Catégorie</th>
                  <th className="px-2 py-1 text-right font-normal">Dépense moyenne</th>
                  <th className="px-2 py-1 text-right font-normal">Objectif actuel</th>
                  <th className="px-2 py-1 text-right font-normal">Objectif proposé</th>
                </tr>
              </thead>
              <tbody>
                {lines.map((l) => {
                  const average = "average" in l ? l.average : null;
                  return (
                    <tr key={l.id} className="border-b border-zinc-100">
                      <td className="py-1.5">
                        {l.kind !== "branch" && (l.proposed !== null || l.kind === "own") && (
                          <input
                            type="checkbox"
                            checked={isChecked(l.id, l.kind)}
                            onChange={() => flip(l.id)}
                            aria-label={
                              l.kind === "own"
                                ? `Remplacer l'objectif actuel de ${l.name}`
                                : `Enregistrer l'objectif proposé pour ${l.name}`
                            }
                          />
                        )}
                      </td>
                      <td className="py-1.5">
                        {l.name}
                        {l.name === SAVINGS_GROUP && <span className="text-xs text-zinc-500"> (minimum visé)</span>}
                      </td>
                      <td className="px-2 py-1.5 text-right tabular-nums text-zinc-500">
                        {average !== null ? formatEuro(average) : ""}
                      </td>
                      <td
                        className="px-2 py-1.5 text-right tabular-nums text-zinc-500"
                        title={l.kind === "branch" ? "Somme des objectifs de ses sous-catégories : gardés" : undefined}
                      >
                        {l.current !== null ? `${l.kind === "branch" ? "Σ " : ""}${formatEuro(l.current)}` : ""}
                      </td>
                      <td className="px-2 py-1.5 text-right tabular-nums">
                        {l.proposed !== null ? (
                          <span className="font-medium">{formatEuro(l.proposed)}</span>
                        ) : (
                          <span className="text-xs text-zinc-500">{l.kind === "new" ? "aucune" : "gardé"}</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
            <p className="mt-2 text-xs text-zinc-500">
              Arrondi vers le bas à {TARGET_STEP} €. Cochez la ligne d&apos;un objectif déjà fixé pour le remplacer.
            </p>
            <div className="mt-3 flex items-center gap-3">
              <button type="button" className="btn-primary" disabled={busy || toSave.length === 0} onClick={save}>
                {toSave.length > 1 ? `Enregistrer ${toSave.length} objectifs` : "Enregistrer l'objectif"}
              </button>
              {message && <span className="text-sm text-green-700">{message}</span>}
            </div>
          </>
        )}
        {error && <p className="mt-2 text-sm text-red-700">{error}</p>}
      </>
    );
  }

  return (
    <section className="rounded-lg border border-zinc-200 bg-white p-4">
      <div className="flex items-baseline justify-between gap-3">
        <h2 className="font-semibold">Proposer des objectifs</h2>
        <button
          type="button"
          onClick={() => setOpen(!open)}
          className="text-xs text-zinc-600 underline hover:text-zinc-900 hover:no-underline"
        >
          {open ? "Masquer" : "Afficher"}
        </button>
      </div>
      {open && <div className="mt-3">{body}</div>}
    </section>
  );
}
