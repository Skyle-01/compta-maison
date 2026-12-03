import Link from "next/link";
import AccountDot from "@/components/AccountDot";
import OperationNote from "@/components/OperationNote";
import SignedAmount from "@/components/SignedAmount";
import { formatEuro, frenchDate, type Account, type Transaction, type TransferMode } from "@/lib/api";

/** A row the user declared "not a transfer": say so, with a way back to automatic detection. */
function NotTransferBadge({ tx, onAuto }: { tx: Transaction; onAuto: () => void }) {
  if (!tx.kind_manual) return null;
  return (
    <span className="text-xs text-zinc-500" title="Décision manuelle : n'est pas un virement">
      ✎ pas un virement ·{" "}
      <button onClick={onAuto} className="text-zinc-600 hover:text-zinc-900" title="Revenir à la détection automatique">
        Auto
      </button>
    </span>
  );
}

export default function TransactionRow({
  tx,
  accounts,
  checked,
  checkDisabled,
  onToggle,
  onSetMode,
}: {
  tx: Transaction;
  accounts: Account[];
  checked: boolean;
  checkDisabled: boolean;
  onToggle: () => void;
  onSetMode: (mode: TransferMode, message: string) => void;
}) {
  const backToAuto = () => onSetMode("auto", "Détection automatique rétablie.");
  return (
    <tr className="border-t border-zinc-100 align-top">
      <td className="px-2 py-1.5">
        <input
          type="checkbox"
          checked={checked}
          disabled={checkDisabled}
          onChange={onToggle}
          aria-label="Sélectionner"
        />
      </td>
      <td className="whitespace-nowrap px-3 py-1.5">{frenchDate(tx.date_valeur)}</td>
      <td className="max-w-md truncate px-3 py-1.5" title={tx.libelle}>
        {tx.libelle}
      </td>
      <td className="whitespace-nowrap px-3 py-1.5 text-zinc-500">
        <AccountDot accounts={accounts} code={tx.account_id} />
        {tx.account_id ?? tx.account}
      </td>
      <td className="whitespace-nowrap px-3 py-1.5 text-right">
        <SignedAmount tx={tx} />
      </td>
      <td className="px-3 py-1.5">
        {tx.kind === "transfer" ? (
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span
              className="inline-block rounded bg-zinc-100 px-2 py-0.5 text-zinc-500"
              title="Virement / mouvement d'épargne - exclu des revenus/dépenses"
            >
              ⇄ virement
            </span>
            {tx.kind_manual && (
              <span className="text-zinc-500" title="Décision manuelle">
                ✎
              </span>
            )}
            {(tx.transfer_group_id != null || tx.kind_manual) && (
              <button
                onClick={() => onSetMode("none", "Virement dissocié.")}
                className="text-zinc-600 hover:text-zinc-900"
                title="Ce n'est pas un virement : compter dans les revenus/dépenses"
              >
                Dissocier
              </button>
            )}
            {tx.kind_manual && (
              <button
                onClick={backToAuto}
                className="text-zinc-600 hover:text-zinc-900"
                title="Revenir à la détection automatique"
              >
                Auto
              </button>
            )}
          </div>
        ) : tx.category_id ? (
          <div className="flex flex-wrap items-center gap-2">
            <span>
              {tx.category}
              {tx.split_category && (
                <span title={`${formatEuro(tx.split_amount ?? 0)} dans ${tx.split_category}`}>
                  {" + "}
                  {tx.split_category}
                </span>
              )}
            </span>
            <NotTransferBadge tx={tx} onAuto={backToAuto} />
            {tx.category_manual ? (
              <span className="text-xs text-zinc-500" title="Assigné manuellement">
                ✎
              </span>
            ) : tx.rule_id != null ? (
              <span className="text-xs text-zinc-500" title={`Classé par la règle « ${tx.rule_pattern} »`}>
                ⚙
              </span>
            ) : null}
            <OperationNote note={tx.note} className="text-xs" />
          </div>
        ) : (
          <div className="flex flex-wrap items-center gap-2">
            <Link
              href="/a-classer"
              className="rounded border border-amber-400 bg-amber-50 px-2 py-0.5 text-xs text-amber-800 hover:bg-amber-100"
              title="Classer cette opération dans la page « À classer »"
            >
              À classer
            </Link>
            <NotTransferBadge tx={tx} onAuto={backToAuto} />
          </div>
        )}
      </td>
    </tr>
  );
}
