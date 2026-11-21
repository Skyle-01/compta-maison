import type { Category, CategoryAverages } from "./api";
import { incomeReference } from "./budget";

/** Pure helper behind « Proposer des objectifs » (Budget page): turns the average spending, the
 *  average income and a savings share into one monthly target per top-level group. */

/** Targets are rounded down to a multiple of this many euros. */
export const TARGET_STEP = 5;
export const DEFAULT_SAVINGS_PERCENT = 10;

export const SAVINGS_GROUP = "Épargne";
/** Top-level groups that never get a spending target (income, deficit, savings goal). */
const NO_SPENDING_TARGET = ["Revenus", "Déficit", SAVINGS_GROUP];

/** How a row relates to the targets already set:
 *  - `new`: no target in its branch, a proposal is offered;
 *  - `own`: the group carries its own target, kept unless the owner asks to replace it;
 *  - `branch`: a sub-category carries one (one target per branch), kept, never replaceable here. */
export type SuggestionKind = "new" | "own" | "branch";

export interface SuggestionRow {
  id: number;
  name: string;
  kind: SuggestionKind;
  /** Net monthly spending over the window (refunds netted); 0 for a kept group without spending. */
  average: number;
  /** The target now: the group's own, else the Σ of its sub-categories'; null = none. */
  current: number | null;
  /** The target to apply; null = nothing (kept as is, or too small to round to a step). */
  proposed: number | null;
}

export interface Suggestion {
  /** Average monthly income of the window (the `Revenus` group, net). */
  income: number;
  /** Money reserved for savings: the existing goal when kept, else the share of the income. */
  savings: number;
  /** Σ of the targets kept as they are. */
  kept: number;
  /** Income − savings − kept targets: what the proposals share. May be negative. */
  remainder: number;
  /** Share of each average that fits in the remainder (1 = the averages fit entirely). */
  ratio: number;
  /** The `Épargne` row, when that category exists (its target is the savings goal). */
  savingsRow: Pick<SuggestionRow, "id" | "kind" | "current" | "proposed"> | null;
  rows: SuggestionRow[];
}

/** Round down to a multiple of `step`, tolerating float noise (4.999999 for 5). */
export function floorToStep(value: number, step = TARGET_STEP): number {
  return Math.floor(value / step + 1e-9) * step;
}

/** A typed percentage ("10", "12,5") between 0 and 100; null when it is not one. */
export function parsePercent(text: string): number | null {
  const cleaned = text.replace(/[\s%]/g, "").replace(",", ".");
  if (!cleaned) return null;
  const value = Number(cleaned);
  return Number.isFinite(value) && value >= 0 && value <= 100 ? value : null;
}

/**
 * Proposal: `percent` % of the income goes to savings, then the income left once the kept targets
 * are paid is shared between the groups to propose, in proportion to their average spending
 * (never above the average: spending less than the remainder gives the average itself), rounded
 * down. `replace` = ids of groups holding their own target that the owner wants to replace: they
 * join the sharing instead of being kept. Only top-level groups get targets (one per branch).
 */
export function suggestTargets(
  avg: CategoryAverages,
  categories: Pick<Category, "id" | "name" | "parent_id" | "budget_target">[],
  percent: number,
  replace: ReadonlySet<number> = new Set(),
): Suggestion {
  const income = incomeReference(avg);
  const roots = new Map(categories.filter((c) => c.parent_id == null).map((c) => [c.id, c]));

  const savingsCat = [...roots.values()].find((c) => c.name === SAVINGS_GROUP);
  const savingsKept = savingsCat?.budget_target != null && !replace.has(savingsCat.id);
  const savings = savingsKept
    ? (savingsCat?.budget_target ?? 0)
    : floorToStep((Math.max(income, 0) * percent) / 100);

  const rows: SuggestionRow[] = [];
  for (const g of avg.groups) {
    const root = roots.get(g.id);
    if (!root || NO_SPENDING_TARGET.includes(g.name)) continue;
    const kind: SuggestionKind = root.budget_target != null ? "own" : g.target != null ? "branch" : "new";
    const average = Math.round((g.expenses - g.income) * 100) / 100;
    if (average <= 0 && g.target == null) continue; // income side or nothing spent: no target to offer
    rows.push({ id: g.id, name: g.name, kind, average, current: g.target, proposed: null });
  }

  const isKept = (r: SuggestionRow) => r.kind === "branch" || (r.kind === "own" && !replace.has(r.id));
  const kept = rows.filter(isKept).reduce((sum, r) => sum + (r.current ?? 0), 0);
  const shared = rows.filter((r) => !isKept(r) && r.average > 0);
  const total = shared.reduce((sum, r) => sum + r.average, 0);
  const remainder = Math.round((income - savings - kept) * 100) / 100;
  const ratio = remainder > 0 && total > 0 ? Math.min(1, remainder / total) : 0;
  for (const r of shared) {
    const target = floorToStep(r.average * ratio);
    r.proposed = target > 0 ? target : null;
  }

  return {
    income,
    savings,
    kept: Math.round(kept * 100) / 100,
    remainder,
    ratio,
    savingsRow: savingsCat
      ? {
          id: savingsCat.id,
          kind: savingsCat.budget_target != null ? "own" : "new",
          current: savingsCat.budget_target,
          proposed: savingsKept || savings <= 0 ? null : savings,
        }
      : null,
    rows,
  };
}
