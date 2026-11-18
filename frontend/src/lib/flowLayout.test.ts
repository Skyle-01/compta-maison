import { describe, expect, it } from "vitest";
import { busiestColumn, flowColumns, flowLayout, linkPath } from "./flowLayout";
import type { FlowData } from "./moneyFlow";

// Salaire → Budget → Fixe → {Loyer, EDF}, plus Budget → Reste: four columns, the last one holding
// the three terminal nodes (Reste is pushed there from column 2).
const FLOW: FlowData = {
  nodes: [
    { name: "Salaire", role: "income" },
    { name: "Budget", role: "budget" },
    { name: "Fixe", role: "expense" },
    { name: "Loyer", role: "expense" },
    { name: "EDF", role: "expense" },
    { name: "Reste", role: "net" },
  ],
  links: [
    { source: 0, target: 1, value: 1000, role: "income" },
    { source: 1, target: 2, value: 600, role: "expense" },
    { source: 2, target: 3, value: 400, role: "expense" },
    { source: 2, target: 4, value: 200, role: "expense" },
    { source: 1, target: 5, value: 400, role: "net" },
  ],
};
const OPTIONS = { width: 310, height: 200, nodeWidth: 10, nodePadding: 20 };

describe("flowColumns", () => {
  it("places a node at its longest path from a source, terminal nodes in the last column", () => {
    expect(flowColumns(FLOW)).toEqual([0, 1, 2, 3, 3, 3]);
    expect(busiestColumn(FLOW)).toBe(3);
  });
});

describe("flowLayout", () => {
  const { nodes, links } = flowLayout(FLOW, OPTIONS);
  const byName = (name: string) => nodes.find((n) => n.name === name)!;

  it("fills the height with the busiest column and centres the shorter ones", () => {
    // The last column binds the scale: (200 - 2 gaps × 20) / 1000 = 0.16 px per euro.
    expect(byName("Loyer").y).toBeCloseTo(0);
    expect(byName("Reste").y + byName("Reste").height).toBeCloseTo(200);
    for (const name of ["Salaire", "Budget"]) {
      const n = byName(name);
      expect(n.y).toBeCloseTo(200 - (n.y + n.height)); // same gap above and below
    }
    expect(byName("Budget").height).toBeCloseTo(160);
    expect(byName("Fixe").height).toBeCloseTo(96);
  });

  it("reserves room in a skipped column, under the nodes that sit there", () => {
    // Column 2 holds Fixe (96 px), a gap and the room of the Budget → Reste band (64 px): 180 px, centred.
    const toReste = links[4];
    expect(byName("Fixe").y).toBeCloseTo(10);
    expect(toReste.via).toHaveLength(1);
    expect(toReste.via[0].y - toReste.width / 2).toBeCloseTo(byName("Fixe").y + byName("Fixe").height + 20);
    expect(toReste.via[0].enterX).toBe(200);
    expect(toReste.via[0].exitX).toBe(210);
    expect(links[0].via).toEqual([]);
  });

  it("keeps each column in array order and spreads the columns across the width", () => {
    expect(byName("Loyer").y).toBeLessThan(byName("EDF").y);
    expect(byName("EDF").y).toBeLessThan(byName("Reste").y);
    expect(nodes.map((n) => n.x)).toEqual([0, 100, 200, 300, 300, 300]);
  });

  it("flags where a path starts and ends", () => {
    expect(nodes.filter((n) => n.isSource).map((n) => n.name)).toEqual(["Salaire"]);
    expect(nodes.filter((n) => n.isTerminal).map((n) => n.name)).toEqual(["Loyer", "EDF", "Reste"]);
  });

  it("stacks a node's bands in the order of their other end, edge to edge", () => {
    const budget = byName("Budget");
    const [toFixe, toReste] = [links[1], links[4]];
    expect(toFixe.width).toBeCloseTo(96);
    expect(toFixe.sourceY - toFixe.width / 2).toBeCloseTo(budget.y); // Fixe sits above Reste
    expect(toReste.sourceY - toReste.width / 2).toBeCloseTo(toFixe.sourceY + toFixe.width / 2);
    expect(toReste.sourceY + toReste.width / 2).toBeCloseTo(budget.y + budget.height);
    expect(toReste.sourceX).toBe(budget.x + budget.width);
    expect(toReste.targetX).toBe(byName("Reste").x);
    expect(toReste.targetY).toBeCloseTo(byName("Reste").y + byName("Reste").height / 2);
  });

  it("lines up a group's own leaf below its sub-groups instead of crossing them", () => {
    // G1 has a sub-group (Sub → Leaf) and a leaf of its own (Direct) that skips Sub's column; so does G2's.
    const flow: FlowData = {
      nodes: [
        { name: "Salaire", role: "income" },
        { name: "Budget", role: "budget" },
        { name: "G1", role: "expense" },
        { name: "G2", role: "expense" },
        { name: "Sub", role: "expense" },
        { name: "Leaf", role: "expense" },
        { name: "Direct", role: "expense" },
        { name: "Other", role: "expense" },
      ],
      links: [
        { source: 0, target: 1, value: 1000, role: "income" },
        { source: 1, target: 2, value: 600, role: "expense" },
        { source: 1, target: 3, value: 400, role: "expense" },
        { source: 2, target: 4, value: 200, role: "expense" },
        { source: 2, target: 6, value: 400, role: "expense" },
        { source: 3, target: 7, value: 400, role: "expense" },
        { source: 4, target: 5, value: 200, role: "expense" },
      ],
    };
    const placed = flowLayout(flow, OPTIONS);
    const node = (name: string) => placed.nodes.find((n) => n.name === name)!;
    const [toDirect, toOther] = [placed.links[4], placed.links[5]];
    // Column 3 reads Sub, then G1's skipping band, then G2's: none overlaps Sub or another.
    const subBottom = node("Sub").y + node("Sub").height;
    expect(toDirect.via[0].y - toDirect.width / 2).toBeGreaterThan(subBottom);
    expect(toOther.via[0].y - toOther.width / 2).toBeGreaterThan(toDirect.via[0].y + toDirect.width / 2 - 0.001);
    expect(node("Leaf").y).toBeLessThan(node("Direct").y);
    expect(node("Direct").y).toBeLessThan(node("Other").y);
  });

  it("draws a link as one curve, plus a straight run across each skipped column", () => {
    expect(linkPath(links[0])).toMatch(/^M[\d.]+,[\d.]+ C[^L]+$/);
    expect(linkPath(links[4])).toMatch(/^M[\d.]+,[\d.]+ C[^L]+ L[\d.]+,[\d.]+ C[^L]+$/);
  });

  it("draws nothing tall for a graph without links", () => {
    const empty = flowLayout({ nodes: [{ name: "Budget", role: "budget" }], links: [] }, OPTIONS);
    expect(empty.nodes[0].height).toBe(0);
    expect(empty.links).toEqual([]);
  });
});
