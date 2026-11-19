import { describe, expect, it } from "vitest";
import type { AverageNode, CategoryAverages } from "./api";
import { floorToStep, parsePercent, suggestTargets } from "./budgetSuggest";

const node = (id: number, name: string, over: Partial<AverageNode> = {}): AverageNode => ({
  id,
  name,
  expenses: 0,
  income: 0,
  month_expenses: null,
  month_income: null,
  target: null,
  children: [],
  ...over,
});

const averages = (groups: AverageNode[]): CategoryAverages => ({
  months: 6,
  first_month: "2026-03",
  last_month: "2026-08",
  current_month: "2026-09",
  month: null,
  totals: { income: 0, expenses: 0, epargne: 0, desepargne: 0, reste: 0 },
  groups,
  uncategorized: { expenses: 0, income: 0, month_expenses: null, month_income: null },
  offset: { value: 0, month_value: null },
  savings: [],
});

const cat = (id: number, name: string, budget_target: number | null = null, parent_id: number | null = null) => ({
  id,
  name,
  parent_id,
  budget_target,
});

// Income 3000, spending 1500 (Logement) + 900 (Courses) + 300 (Loisirs).
const GROUPS = [
  node(1, "Revenus", { income: 3000 }),
  node(2, "Logement", { expenses: 1500 }),
  node(3, "Courses", { expenses: 900 }),
  node(4, "Loisirs", { expenses: 300 }),
  node(5, "Épargne"),
  node(6, "Déficit"),
];
const CATS = [
  cat(1, "Revenus"),
  cat(2, "Logement"),
  cat(3, "Courses"),
  cat(4, "Loisirs"),
  cat(5, "Épargne"),
  cat(6, "Déficit"),
];

describe("budgetSuggest", () => {
  it("rounds down to a step and parses a percentage", () => {
    expect(floorToStep(137.9)).toBe(135);
    expect(floorToStep(4.999999999)).toBe(5);
    expect(floorToStep(4.9)).toBe(0);
    expect(parsePercent("10")).toBe(10);
    expect(parsePercent("12,5 %")).toBe(12.5);
    expect(parsePercent("")).toBeNull();
    expect(parsePercent("101")).toBeNull();
    expect(parsePercent("-1")).toBeNull();
    expect(parsePercent("abc")).toBeNull();
  });

  it("proposes the rounded averages when they fit under the income left after savings", () => {
    const s = suggestTargets(averages(GROUPS), CATS, 10);
    // 3000 - 300 savings = 2700 to share; spending is 2700, so the ratio is exactly 1
    expect(s.income).toBe(3000);
    expect(s.savings).toBe(300);
    expect(s.remainder).toBe(2700);
    expect(s.ratio).toBe(1);
    expect(s.rows.map((r) => [r.name, r.proposed])).toEqual([
      ["Logement", 1500],
      ["Courses", 900],
      ["Loisirs", 300],
    ]);
    expect(s.savingsRow).toEqual({ id: 5, kind: "new", current: null, proposed: 300 });
  });

  it("never raises a target above the average when there is room to spare", () => {
    const s = suggestTargets(averages(GROUPS), CATS, 0);
    expect(s.ratio).toBe(1);
    expect(s.rows.map((r) => r.proposed)).toEqual([1500, 900, 300]);
    expect(s.savingsRow?.proposed).toBeNull(); // 0 % saved: no goal to set
  });

  it("scales every average down by the same share when spending exceeds the remainder", () => {
    const s = suggestTargets(averages(GROUPS), CATS, 20);
    // 3000 - 600 = 2400 for 2700 of spending: ratio 8/9
    expect(s.ratio).toBeCloseTo(8 / 9);
    expect(s.rows.map((r) => r.proposed)).toEqual([1330, 800, 265]);
  });

  it("keeps the targets already set and shares what they leave", () => {
    const cats = CATS.map((c) => (c.id === 2 ? { ...c, budget_target: 1000 } : c));
    const groups = GROUPS.map((g) => (g.id === 2 ? { ...g, target: 1000 } : g));
    const s = suggestTargets(averages(groups), cats, 10);
    expect(s.kept).toBe(1000);
    expect(s.remainder).toBe(1700); // 3000 - 300 - 1000
    expect(s.rows[0]).toMatchObject({ name: "Logement", kind: "own", current: 1000, proposed: null });
    // 1700 for 1200 of average spending: ratio capped at 1
    expect(s.rows.slice(1).map((r) => r.proposed)).toEqual([900, 300]);
  });

  it("puts a group back in the sharing when its own target is to be replaced", () => {
    const cats = CATS.map((c) => (c.id === 2 ? { ...c, budget_target: 1000 } : c));
    const groups = GROUPS.map((g) => (g.id === 2 ? { ...g, target: 1000 } : g));
    const s = suggestTargets(averages(groups), cats, 10, new Set([2]));
    expect(s.kept).toBe(0);
    expect(s.rows.map((r) => r.proposed)).toEqual([1500, 900, 300]);
  });

  it("keeps a group whose sub-category already has a target, with its sum", () => {
    const groups = GROUPS.map((g) =>
      g.id === 3 ? { ...g, target: 400, children: [node(7, "Marché", { expenses: 400, target: 400 })] } : g,
    );
    const cats = [...CATS, cat(7, "Marché", 400, 3)];
    const s = suggestTargets(averages(groups), cats, 10, new Set([3])); // not replaceable
    expect(s.rows.find((r) => r.id === 3)).toMatchObject({ kind: "branch", current: 400, proposed: null });
    expect(s.kept).toBe(400);
  });

  it("keeps an existing savings goal unless it is to be replaced", () => {
    const cats = CATS.map((c) => (c.id === 5 ? { ...c, budget_target: 500 } : c));
    const kept = suggestTargets(averages(GROUPS), cats, 10);
    expect(kept.savings).toBe(500);
    expect(kept.savingsRow).toEqual({ id: 5, kind: "own", current: 500, proposed: null });
    const replaced = suggestTargets(averages(GROUPS), cats, 10, new Set([5]));
    expect(replaced.savings).toBe(300);
    expect(replaced.savingsRow?.proposed).toBe(300);
  });

  it("proposes nothing when the income does not cover the savings and the kept targets", () => {
    const cats = CATS.map((c) => (c.id === 2 ? { ...c, budget_target: 2800 } : c));
    const groups = GROUPS.map((g) => (g.id === 2 ? { ...g, target: 2800 } : g));
    const s = suggestTargets(averages(groups), cats, 10);
    expect(s.remainder).toBe(-100);
    expect(s.ratio).toBe(0);
    expect(s.rows.every((r) => r.proposed === null)).toBe(true);
  });

  it("skips income groups, deficit and groups without spending", () => {
    const groups = [...GROUPS, node(8, "Divers", { expenses: 2, income: 5 })];
    const s = suggestTargets(averages(groups), [...CATS, cat(8, "Divers")], 10);
    expect(s.rows.map((r) => r.name)).toEqual(["Logement", "Courses", "Loisirs"]);
  });

  it("drops a proposal that rounds down to zero", () => {
    const groups = [...GROUPS, node(8, "Timbres", { expenses: 3 })];
    const s = suggestTargets(averages(groups), [...CATS, cat(8, "Timbres")], 10);
    expect(s.rows.find((r) => r.name === "Timbres")).toMatchObject({ average: 3, proposed: null });
  });

  it("offers no savings row when the category does not exist", () => {
    const s = suggestTargets(averages(GROUPS), CATS.filter((c) => c.name !== "Épargne"), 10);
    expect(s.savingsRow).toBeNull();
    expect(s.savings).toBe(300); // still reserved when sharing the rest
  });
});
