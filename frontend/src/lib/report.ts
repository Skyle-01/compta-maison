/** Pure helpers for the printable report (/rapport). */
import {
  type AverageNode,
  type AveragePeriod,
  type CategoryAverages,
  type CategoryNode,
  type Dashboard,
  type MonthTotals,
  type Transaction,
  formatEuro,
  frenchMonth,
} from "./api";
import { gapTone, ownTarget, periodSummary } from "./averages";

/** Budget months in the « Les derniers mois » statement. */
export const STATEMENT_MONTHS = 6;
/** The period every report average covers (complete budget months). */
export const REPORT_AVERAGE: AveragePeriod = "12";
/** What `REPORT_AVERAGE` covers, as the « Comment lire » boxes say it. */
export const REPORT_AVERAGE_TEXT = `les ${REPORT_AVERAGE} derniers mois clos`;
/** A month worth highlighting: at least this many euros away from the average and this share of it. */
export const NOTABLE_MIN = 20;
export const NOTABLE_RATIO = 0.2;

const EPS = 0.005;
const nonZero = (value: number | null | undefined) => Math.abs(value ?? 0) >= EPS;

/** A table cell's amount: nothing without a value, a dash for zero. */
export const cell = (value: number | null): string =>
  value === null ? "" : Math.abs(value) < EPS ? "–" : formatEuro(value);

export const REPORT_NAME = "Comptes du foyer";

/** "Comptes du foyer - septembre 2026": the report heading and the PDF's default file name. */
export function reportTitle(month: string): string {
  return `${REPORT_NAME} - ${frenchMonth(month)}`;
}

/** Whether the averages payload's month is the latest budget month, still filling. */
export function isFilling(avg: CategoryAverages): boolean {
  return avg.month !== null && avg.month === avg.current_month;
}

/** The month the report covers by default: the latest complete month (the latest one is still filling
 *  until the next paycheck), else the only one. `available` is newest first, like
 *  Dashboard.months_available. */
export function reportMonth(available: string[]): string | null {
  return available[1] ?? available[0] ?? null;
}

/** The dashboard's « Exporter » link: to the Export page with the month shown preselected, unless it is
 *  the month still filling (the page then defaults to the latest complete month). */
export function exportLink(month: string, available: string[]): string {
  return month === available[0] ? "/export" : `/export?month=${month}`;
}

/** The statement's columns, oldest first: up to `STATEMENT_MONTHS` budget months ending with `month`. */
export function statementMonths(available: string[], month: string): string[] {
  return available
    .filter((m) => m <= month)
    .slice(0, STATEMENT_MONTHS)
    .reverse();
}

export interface StatementRow {
  key: string;
  label: string;
  /** One value per statement month. */
  values: number[];
  /** The average month; null while no budget month is complete. */
  average: number | null;
  /** An explanatory line (Non classé) rather than a category. */
  muted?: boolean;
}

export interface StatementSection {
  kind: "income" | "expenses" | "savings";
  title: string;
  rows: StatementRow[];
  total: StatementRow;
}

export interface Statement {
  months: string[];
  sections: StatementSection[];
  reste: StatementRow;
}

export type Totals = Omit<MonthTotals, "month">;
const NO_TOTALS: Totals = { income: 0, expenses: 0, epargne: 0, desepargne: 0, reste: 0 };

/** Every leaf below `nodes`, named by its path from them (« Sortie / Bar »). */
function leaves(nodes: AverageNode[], prefix = ""): { node: AverageNode; name: string }[] {
  return nodes.flatMap((n) => {
    const name = prefix ? `${prefix} / ${n.name}` : n.name;
    return n.children.length === 0 ? [{ node: n, name }] : leaves(n.children, name);
  });
}

/** Rows keyed across the columns: `pick` reads one column's value for each key (absent = 0). */
function collect(
  columns: CategoryAverages[],
  pick: (avg: CategoryAverages) => { key: string; label: string; value: number; average: number }[],
  hasAverage: boolean,
): StatementRow[] {
  const rows = new Map<string, StatementRow>();
  const row = (key: string, label: string) => {
    let r = rows.get(key);
    if (!r) {
      r = { key, label, values: columns.map(() => 0), average: hasAverage ? 0 : null };
      rows.set(key, r);
    }
    return r;
  };
  columns.forEach((avg, i) => {
    for (const { key, label, value } of pick(avg)) row(key, label).values[i] = value;
  });
  // Every column shares the same averaging window: read the averages from the last one.
  if (hasAverage && columns.length > 0) {
    for (const { key, label, average } of pick(columns[columns.length - 1])) row(key, label).average = average;
  }
  return [...rows.values()]
    .filter((r) => nonZero(r.average) || r.values.some(nonZero))
    .sort((a, b) => (b.average ?? 0) - (a.average ?? 0) || a.label.localeCompare(b.label, "fr"));
}

const cents = (value: number) => Math.round(value * 100) / 100;

/** The cards net of refunds: `offset` (refunds on spending categories + spending on income
 *  categories, see CategoryAverages.offset) counts on both sides of the cards, so taking it off
 *  both leaves each category net and the reste unchanged. */
export function netOfRefunds<T extends { income: number; expenses: number }>(totals: T, offset: number): T {
  return { ...totals, income: cents(totals.income - offset), expenses: cents(totals.expenses - offset) };
}

/** The « Les derniers mois » statement: one column per budget month (`columns`, oldest first, each
 *  the averages payload for that month, all over the same window) plus the average month.
 *  Income is listed by source (income-side leaves, as the Sankey does), spending by top-level
 *  category, savings by account, every category net of its refunds; Non classé closes each side.
 *  Totals are the cards (`history`) net of refunds, so a column's rows add up to its total. */
export function buildStatement(columns: CategoryAverages[], history: MonthTotals[]): Statement {
  const months = columns.map((c) => c.month ?? "");
  const last = columns[columns.length - 1];
  const hasAverage = columns.length > 0 && last.months > 0;
  const averageTotals = hasAverage ? netOfRefunds(last.totals, last.offset.value) : null;
  const byMonth = new Map(history.map((h) => [h.month, h]));
  const monthTotals = columns.map((c, i) =>
    netOfRefunds(byMonth.get(months[i]) ?? NO_TOTALS, c.offset.month_value ?? 0),
  );
  const total = (key: string, label: string, pick: (t: Totals) => number): StatementRow => ({
    key,
    label,
    values: monthTotals.map(pick),
    average: averageTotals ? pick(averageTotals) : null,
  });
  const muted = (rows: StatementRow[]) => rows.map((r) => ({ ...r, muted: true }));

  const income: StatementSection = {
    kind: "income",
    title: "Revenus",
    rows: [
      ...collect(
        columns,
        (a) =>
          leaves(a.groups).map(({ node }) => ({
            key: String(node.id),
            label: node.name,
            value: node.month_income ?? 0,
            average: node.income,
          })),
        hasAverage,
      ),
      ...muted(
        collect(
          columns,
          (a) => [
            {
              key: "unc",
              label: "Non classé",
              value: a.uncategorized.month_income ?? 0,
              average: a.uncategorized.income,
            },
          ],
          hasAverage,
        ),
      ),
    ],
    total: total("income", "Total des revenus", (t) => t.income),
  };

  const expenses: StatementSection = {
    kind: "expenses",
    title: "Dépenses",
    rows: [
      ...collect(
        columns,
        (a) =>
          a.groups.map((g) => ({
            key: String(g.id),
            label: g.name,
            value: g.month_expenses ?? 0,
            average: g.expenses,
          })),
        hasAverage,
      ),
      ...muted(
        collect(
          columns,
          (a) => [
            {
              key: "unc",
              label: "Non classé",
              value: a.uncategorized.month_expenses ?? 0,
              average: a.uncategorized.expenses,
            },
          ],
          hasAverage,
        ),
      ),
    ],
    total: total("expenses", "Total des dépenses", (t) => t.expenses),
  };

  const savings: StatementSection = {
    kind: "savings",
    title: "Épargne",
    rows: collect(
      columns,
      (a) =>
        a.savings.map((s) => ({
          key: s.account_id,
          label: s.name,
          value: (s.month_epargne ?? 0) - (s.month_desepargne ?? 0),
          average: s.epargne - s.desepargne,
        })),
      hasAverage,
    ),
    total: total("epargne", "Épargne nette", (t) => t.epargne - t.desepargne),
  };
  const hasSavings =
    savings.rows.length > 0 || nonZero(savings.total.average) || savings.total.values.some(nonZero);

  return {
    months,
    sections: hasSavings ? [income, expenses, savings] : [income, expenses],
    reste: total("reste", "Reste", (t) => t.reste),
  };
}

export interface BreakdownLine {
  id: number;
  name: string;
  month: number;
  average: number | null;
  target: number | null;
  /** The highlight of the month's amount (see `notable`). */
  tone: "good" | "bad" | null;
}

export interface BreakdownGroup extends BreakdownLine {
  leaves: BreakdownLine[];
}

export type BreakdownSide = "expenses" | "income";

/** The month's spending (or income) per top-level category and its leaves (named by their path
 *  below the group), largest first, with the average month and, for spending, the target; a
 *  category with none of it this month nor on average is left out. */
export function breakdown(avg: CategoryAverages, side: BreakdownSide): BreakdownGroup[] {
  const hasAverage = avg.months > 0;
  const filling = isFilling(avg);
  const line = (n: AverageNode, name: string): BreakdownLine => {
    const month = (side === "expenses" ? n.month_expenses : n.month_income) ?? 0;
    const average = hasAverage ? n[side] : null;
    // Only an own target is comparable (a Σ of children's targets leaves untargeted ones out).
    const target = side === "expenses" && ownTarget(n) ? n.target : null;
    return { id: n.id, name, month, average, target, tone: notable(month, average, side === "income", target, filling) };
  };
  const relevant = (l: BreakdownLine) => nonZero(l.month) || nonZero(l.average);
  const order = (a: BreakdownLine, b: BreakdownLine) =>
    b.month - a.month || (b.average ?? 0) - (a.average ?? 0) || a.name.localeCompare(b.name, "fr");
  return avg.groups
    .map((g) => ({
      ...line(g, g.name),
      leaves: leaves(g.children)
        .map(({ node, name }) => line(node, name))
        .filter(relevant)
        .sort(order),
    }))
    .filter(relevant)
    .sort(order);
}

/** Whether a month's amount deserves a highlight: "bad" for spending over its target, else the
 *  gap's tone when the month is at least NOTABLE_MIN € and NOTABLE_RATIO of the average away from
 *  it; null for an ordinary month (or no average to compare with). A month still filling (`filling`)
 *  is below its average almost everywhere, so only an amount already above it is highlighted. */
export function notable(
  month: number,
  average: number | null,
  goodIsUp: boolean,
  target: number | null = null,
  filling = false,
): "good" | "bad" | null {
  if (target !== null && month - target >= EPS) return "bad";
  if (average === null) return null;
  const gap = month - average;
  if (filling && gap < 0) return null;
  if (Math.abs(gap) < NOTABLE_MIN || Math.abs(gap) < NOTABLE_RATIO * Math.abs(average)) return null;
  const tone = gapTone(gap, goodIsUp);
  return tone === "flat" ? null : tone;
}

export interface ReportCard {
  label: string;
  value: number;
  /** How a screen colours the value: green/red by nature or sign, violet savings (amber when negative). */
  tone: "good" | "bad" | "save" | "warn";
  /** Whether a rise is good news (everything but Dépenses): colours the gap or delta beside it. */
  goodIsUp: boolean;
}

/** The four reconciling cards of `totals` (Revenus - Dépenses - Épargne = Reste), in that order. */
export function reportCards(totals: Totals): ReportCard[] {
  const epargne = totals.epargne - totals.desepargne;
  return [
    { label: "Revenus", value: totals.income, tone: "good", goodIsUp: true },
    { label: "Dépenses", value: totals.expenses, tone: "bad", goodIsUp: false },
    { label: "Épargne", value: epargne, tone: epargne >= 0 ? "save" : "warn", goodIsUp: true },
    { label: "Reste", value: totals.reste, tone: totals.reste >= 0 ? "good" : "bad", goodIsUp: true },
  ];
}

export interface AverageLine {
  id: number | string;
  name: string;
  value: number;
  /** The category's own monthly target (spending only); null when it has none. */
  target: number | null;
}

export interface AverageGroup extends AverageLine {
  /** Its sub-categories with some money, named by their path below the group. */
  leaves: AverageLine[];
}

export interface AverageMonth {
  /** What the average covers: « sur 12 mois (octobre 2025 – septembre 2026) ». */
  period: string;
  cards: ReportCard[];
  /** Spending per top-level category, largest average first. */
  spending: AverageGroup[];
  /** The unclassed side of the spending and income cards; null when zero. */
  spendingUnclassified: number | null;
  income: AverageGroup[];
  /** The income sources (each income-side leaf), largest first: the PDF's flat view of `income`. */
  incomeSources: AverageLine[];
  incomeUnclassified: number | null;
  /** The average net per savings account (set aside minus withdrawn). */
  savings: AverageLine[];
}

/** The average month of the complete months `avg` covers, net of refunds like the rest of the
 *  report: spending rows + Non classé = the Dépenses card, income rows + Non classé = the Revenus
 *  card, savings rows = the Épargne card. Null while no budget month is complete. */
export function averageMonth(avg: CategoryAverages, period: AveragePeriod): AverageMonth | null {
  const summary = periodSummary(avg, period);
  if (summary === null) return null;
  const byValue = (a: AverageLine, b: AverageLine) => b.value - a.value || a.name.localeCompare(b.name, "fr");
  const nonEmpty = (l: AverageLine) => nonZero(l.value);
  const line = (n: AverageNode, name: string, side: BreakdownSide): AverageLine => ({
    id: n.id,
    name,
    value: n[side],
    target: side === "expenses" && ownTarget(n) ? n.target : null,
  });
  const groups = (side: BreakdownSide): AverageGroup[] =>
    avg.groups
      .map((g) => ({
        ...line(g, g.name, side),
        leaves: leaves(g.children)
          .map(({ node, name }) => line(node, name, side))
          .filter(nonEmpty)
          .sort(byValue),
      }))
      .filter(nonEmpty)
      .sort(byValue);
  const orNull = (value: number) => (nonZero(value) ? value : null);
  return {
    period: summary,
    cards: reportCards(netOfRefunds(avg.totals, avg.offset.value)),
    spending: groups("expenses"),
    spendingUnclassified: orNull(avg.uncategorized.expenses),
    income: groups("income"),
    incomeSources: leaves(avg.groups)
      .map(({ node }) => line(node, node.name, "income"))
      .filter(nonEmpty)
      .sort(byValue),
    incomeUnclassified: orNull(avg.uncategorized.income),
    savings: avg.savings
      .map((s) => ({ id: s.account_id, name: s.name, value: s.epargne - s.desepargne, target: null }))
      .filter(nonEmpty)
      .sort(byValue),
  };
}

/** The balance tree's leaves with some money (below the root), in display order: the nodes whose
 *  operations the report's « Détail par catégorie » lists. */
export function treeLeaves(root: CategoryNode): CategoryNode[] {
  const active = (n: CategoryNode) => n.credit !== 0 || n.debit !== 0;
  const walk = (n: CategoryNode): CategoryNode[] =>
    n.children.filter(active).flatMap((c) => (c.children.length === 0 ? [c] : walk(c)));
  return walk(root);
}

/** The operations under each category of the tree (a group gathers its leaves', each once), by
 *  category id, from the operations listed per leaf (`listLeafOperations`). */
export function operationsByCategory<T extends Pick<Transaction, "id">>(
  root: CategoryNode,
  byLeaf: Map<CategoryNode, T[]>,
): Map<number, T[]> {
  const result = new Map<number, T[]>();
  const walk = (n: CategoryNode): T[] => {
    const ops = n.children.length === 0 ? (byLeaf.get(n) ?? []) : n.children.flatMap(walk);
    const unique = [...new Map(ops.map((t) => [t.id, t])).values()];
    if (n.id !== null) result.set(n.id, unique);
    return unique;
  };
  walk(root);
  return result;
}

/** What the notes say about a category's spending, for « Où part l'argent »: the distinct notes of
 *  its debits, largest debit first, at most `max` (« Resto ×3 » when several share one), then how many
 *  debits are left unnamed. Null when no debit carries a note. */
export function spendingNotes(ops: Pick<Transaction, "debit" | "note">[], max = 3): string | null {
  const debits = ops.filter((t) => t.debit > 0).sort((a, b) => b.debit - a.debit);
  const counts = new Map<string, number>();
  for (const t of debits) {
    const note = t.note?.trim();
    if (note && (counts.has(note) || counts.size < max)) counts.set(note, (counts.get(note) ?? 0) + 1);
  }
  if (counts.size === 0) return null;
  const named = [...counts.values()].reduce((sum, n) => sum + n, 0);
  const others = debits.length - named;
  return [
    ...[...counts].map(([note, n]) => (n > 1 ? `${note} ×${n}` : note)),
    ...(others > 0 ? [`+ ${others} autre${others > 1 ? "s" : ""} opération${others > 1 ? "s" : ""}`] : []),
  ].join(" · ");
}

/** "2026-08-07" -> "07/08": an operation's day in the one-month report. */
export const dayMonth = (date: string): string => `${date.slice(8, 10)}/${date.slice(5, 7)}`;

/** A warning for the reader when operations of the month are still unclassed (they sit in « Non
 *  classé » and may move categories); null when everything is classed. */
export function unclassifiedNote(count: number): string | null {
  if (count <= 0) return null;
  return count === 1
    ? "1 opération du mois n'est pas encore classée : les catégories peuvent encore bouger."
    : `${count} opérations du mois ne sont pas encore classées : les catégories peuvent encore bouger.`;
}

/** The report's months where an account had not started yet (left out of the averages), newest first. */
export function partialInReport(months: string[], partial: string[]): string[] {
  return months.filter((m) => partial.includes(m));
}

/** The « Comment lire » line about the report's partial months (`partialInReport`); null when none. */
export function partialNote(partial: string[]): string | null {
  if (partial.length === 0) return null;
  const who =
    partial.length === 1
      ? `${frenchMonth(partial[0])} est un mois partiel`
      : `${partial.map(frenchMonth).join(", ")} sont des mois partiels`;
  return `${who} : un compte courant n'y avait pas encore commencé, donc les totaux sont incomplets. Ils ne comptent pas dans les moyennes.`;
}

/** The note under the cards: what the averages cover, or why there are none yet. `summary` is
 *  `periodSummary` of the report's average. */
export function averageNote(summary: string | null): string {
  return summary
    ? `Moyennes ${summary}, mois clos uniquement.`
    : "Pas encore de mois clos : les moyennes viendront avec le prochain mois.";
}

/** The note beside a split operation's part listed under a leaf (« scindée, sur 40,00 € »); null
 *  for a whole operation (`total` is set only when the amounts show one part). */
export function splitNote(tx: { total: number | null }): string | null {
  return tx.total === null ? null : `scindée, sur ${formatEuro(tx.total)}`;
}

/** Months of history in the report's Reste chart. */
export const REPORT_TREND_MONTHS = 12;

export interface SummaryParts {
  /** What came in, went out and was set aside: « En septembre 2026, le foyer a gagné … ». */
  story: string;
  /** The answer a reader wants first, without a final period: « Il reste 200,00 € ». */
  verdict: string;
  /** « en moyenne 150,00 € par mois »; null while no budget month is complete. */
  average: string | null;
}

/** The month in plain words for a reader outside the app, in the two parts the mobile page lays out
 *  apart (the verdict first); `reportSummary` joins them in one sentence. */
export function reportSummaryParts(
  month: string,
  d: Pick<Dashboard, "income" | "expenses" | "epargne" | "desepargne" | "reste">,
  averageReste: number | null,
): SummaryParts {
  const story = [
    `En ${frenchMonth(month)}, le foyer a gagné ${formatEuro(d.income)} et dépensé ${formatEuro(d.expenses)}.`,
  ];
  if (nonZero(d.epargne)) story.push(`Il a mis ${formatEuro(d.epargne)} de côté.`);
  if (nonZero(d.desepargne)) story.push(`Il a puisé ${formatEuro(d.desepargne)} dans son épargne.`);
  return {
    story: story.join(" "),
    verdict: d.reste >= 0 ? `Il reste ${formatEuro(d.reste)}` : `Il manque ${formatEuro(-d.reste)}`,
    average: averageReste === null ? null : `en moyenne ${formatEuro(averageReste)} par mois`,
  };
}

/** The month in one plain sentence, e.g. « En septembre 2026, le foyer a gagné … et dépensé … Il a
 *  mis … de côté. Il reste … (en moyenne … par mois). » */
export function reportSummary({ story, verdict, average }: SummaryParts): string {
  return `${story} ${verdict}${average ? ` (${average})` : ""}.`;
}

/** A card of the month with the average month beside it (null while no budget month is complete). */
export type MonthCard = ReportCard & { average: number | null };

/** What the PDF and the mobile page both show of one report month, so the two lay out the same figures. */
export interface MonthFigures {
  /** Revenus, Dépenses, Épargne, Reste of the month, net of refunds like the tables. */
  cards: MonthCard[];
  parts: SummaryParts;
  /** The note under the cards (`averageNote`). */
  averageNote: string;
  /** The warning about unclassed operations; null when there are none. */
  unclassified: string | null;
  /** The Reste chart's months, oldest first, ending with `month`. */
  history: MonthTotals[];
  /** The « Comment lire » line about the partial months of that chart; null when none. */
  partialNote: string | null;
}

/** The figures of `month` from its dashboard payload and the averages payload of the same month. */
export function monthFigures(data: Dashboard, avg: CategoryAverages, month: string): MonthFigures {
  const net = netOfRefunds(data, avg.offset.month_value ?? 0);
  const averageTotals = avg.months > 0 ? netOfRefunds(avg.totals, avg.offset.value) : null;
  const averageCards = averageTotals ? reportCards(averageTotals) : null;
  const history = data.history.filter((h) => h.month <= month).slice(-REPORT_TREND_MONTHS);
  return {
    cards: reportCards(net).map((card, i) => ({ ...card, average: averageCards?.[i].value ?? null })),
    parts: reportSummaryParts(month, net, averageTotals?.reste ?? null),
    averageNote: averageNote(periodSummary(avg, REPORT_AVERAGE)),
    unclassified: unclassifiedNote(data.uncategorized.count),
    history,
    partialNote: partialNote(
      partialInReport(
        history.map((h) => h.month),
        data.months_partial,
      ),
    ),
  };
}
