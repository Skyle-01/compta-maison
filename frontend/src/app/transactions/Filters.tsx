import AccountSelect from "@/components/AccountSelect";
import { useFilters } from "@/components/FiltersProvider";
import PeriodFilter from "@/components/PeriodFilter";
import { transactionsExportUrl } from "@/lib/api";
import { IS_TABLET } from "@/lib/tablet/target";

export default function Filters({
  onlyUncategorized,
  onOnlyUncategorizedChange,
}: {
  onlyUncategorized: boolean;
  onOnlyUncategorizedChange: (checked: boolean) => void;
}) {
  const { monthFilter, account, setAccount } = useFilters();
  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm">
      <label className="flex items-center gap-1.5">
        <input
          type="checkbox"
          checked={onlyUncategorized}
          onChange={(e) => onOnlyUncategorizedChange(e.target.checked)}
        />
        Sans catégorie uniquement
      </label>
      <PeriodFilter withAll />
      <AccountSelect purpose="filter" value={account} onChange={setAccount} />
      {IS_TABLET ? (
        // The link is answered by the server, and the tablet has none.
        <button disabled title="Indisponible sur la tablette" className="btn-secondary">
          Exporter CSV
        </button>
      ) : (
        <a
          href={transactionsExportUrl({
            month: monthFilter,
            account: account ?? undefined,
            uncategorized: onlyUncategorized,
          })}
          download
          className="btn-secondary"
        >
          Exporter CSV
        </a>
      )}
    </div>
  );
}
