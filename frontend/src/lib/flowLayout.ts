import type { FlowData, FlowLink, FlowNodeDatum } from "./moneyFlow";

/** A node placed on the chart, in the layout box's coordinates. */
export interface PlacedNode extends FlowNodeDatum {
  column: number;
  x: number;
  y: number;
  width: number;
  height: number;
  /** The larger of its inflow and outflow (the two match everywhere but at the edges). */
  value: number;
  /** No incoming link: the left edge of a path (labelled to its left). */
  isSource: boolean;
  /** No outgoing link: sits in the last column (labelled to its right). */
  isTerminal: boolean;
}

/** Where a link crosses a column it skips: it enters at `enterX` and leaves at `exitX`, both at `y`. */
export interface LinkStop {
  enterX: number;
  exitX: number;
  y: number;
}

/** A link drawn as a band of `width` whose centre line runs from (sourceX, sourceY) on the right
 *  side of its source to (targetX, targetY) on the left side of its target, through one stop per
 *  column it skips (`via`, in the same room an invisible node reserves there). */
export interface PlacedLink extends FlowLink {
  sourceX: number;
  sourceY: number;
  targetX: number;
  targetY: number;
  width: number;
  via: LinkStop[];
}

export interface FlowLayout {
  nodes: PlacedNode[];
  links: PlacedLink[];
}

export interface FlowLayoutOptions {
  width: number;
  height: number;
  nodeWidth: number;
  /** Vertical gap between two nodes of a column. */
  nodePadding: number;
}

/** Column of each node: its longest path from a source, except that a node feeding nothing goes
 *  to the last column, so every leaf lines up on the right edge. */
export function flowColumns(flow: FlowData): number[] {
  const depth = new Array<number>(flow.nodes.length).fill(0);
  // Links run left to right, so relaxing them as many times as there are nodes settles every depth.
  for (let pass = 0; pass < flow.nodes.length; pass++) {
    let changed = false;
    for (const l of flow.links) {
      if (depth[l.target] < depth[l.source] + 1) {
        depth[l.target] = depth[l.source] + 1;
        changed = true;
      }
    }
    if (!changed) break;
  }
  const last = Math.max(0, ...depth);
  const hasOut = new Set(flow.links.map((l) => l.source));
  return depth.map((d, i) => (hasOut.has(i) ? d : last));
}

/** Items in the busiest column (nodes, plus one per link crossing it), which sets the chart height. */
export function busiestColumn(flow: FlowData): number {
  const columnOf = flowColumns(flow);
  const counts = new Map<number, number>();
  const add = (col: number) => counts.set(col, (counts.get(col) ?? 0) + 1);
  columnOf.forEach(add);
  for (const l of flow.links) {
    for (let col = columnOf[l.source] + 1; col < columnOf[l.target]; col++) add(col);
  }
  return Math.max(0, ...counts.values());
}

/** Lay the Sankey out in a width × height box. Columns are spread evenly across the width; one
 *  value scale serves the whole chart, the largest that lets every column fit, so the busiest
 *  column fills the height and every other column is centred on it (recharts' own layout offers
 *  only relaxation, which let the short income columns drift to the bottom, or top alignment).
 *  A link that skips a column (a group's own leaf, past the sub-groups) reserves its room there
 *  with an invisible item of its own height, so the sub-groups and the skipping bands sit side by
 *  side instead of crossing. Each column is ordered by the position of the item feeding each of its
 *  items (the first link into a node), a node before the skipping links of the same feeder, which
 *  is the non-crossing order `moneyFlow` emits. At each node, links are stacked in the order of the
 *  item at their other end, so bands don't cross where they leave or enter it. */
export function flowLayout(flow: FlowData, { width, height, nodeWidth, nodePadding }: FlowLayoutOptions): FlowLayout {
  const columnOf = flowColumns(flow);
  const last = Math.max(0, ...columnOf);
  const inflow = new Array<number>(flow.nodes.length).fill(0);
  const outflow = new Array<number>(flow.nodes.length).fill(0);
  for (const l of flow.links) {
    outflow[l.source] += l.value;
    inflow[l.target] += l.value;
  }
  const value = flow.nodes.map((_, i) => Math.max(inflow[i], outflow[i]));
  const nodeCount = flow.nodes.length;
  const columnX = (col: number) => (last > 0 ? (col * (width - nodeWidth)) / last : 0);

  // Items: the nodes (their own index), then one invisible item per column a link skips.
  const itemColumn = [...columnOf];
  const itemValue = [...value];
  // chain[k] = the items link k runs through: source, the skipped columns' items, target.
  const chain = flow.links.map((l) => {
    const items = [l.source];
    for (let col = columnOf[l.source] + 1; col < columnOf[l.target]; col++) {
      itemColumn.push(col);
      itemValue.push(l.value);
      items.push(itemColumn.length - 1);
    }
    items.push(l.target);
    return items;
  });
  // The item feeding each item (for a node, through its first incoming link), in the previous column.
  const feeder = new Array<number>(itemColumn.length).fill(-1);
  for (const items of chain) {
    for (let h = 1; h < items.length; h++) if (feeder[items[h]] < 0) feeder[items[h]] = items[h - 1];
  }

  const columns: number[][] = Array.from({ length: last + 1 }, () => []);
  itemColumn.forEach((col, i) => columns[col].push(i));
  const position = new Array<number>(itemColumn.length).fill(0);
  const feederPosition = (i: number) => (feeder[i] < 0 ? -1 : position[feeder[i]]);
  for (const col of columns) {
    col.sort(
      (a, b) =>
        feederPosition(a) - feederPosition(b) || Number(a >= nodeCount) - Number(b >= nodeCount) || a - b,
    );
    col.forEach((item, p) => (position[item] = p));
  }

  // Bands skipping a column on behalf of one feeder touch, like the bands they were cut from.
  const gapBetween = (a: number, b: number) =>
    a >= nodeCount && b >= nodeCount && feeder[a] === feeder[b] ? 0 : nodePadding;
  const gaps = (col: number[]) => col.slice(1).reduce((s, item, p) => s + gapBetween(col[p], item), 0);
  // The value scale that lets each column fit: its items' total over the height left by its gaps.
  const fits = columns
    .map((col) => ({ room: height - gaps(col), total: col.reduce((s, i) => s + itemValue[i], 0) }))
    .filter((c) => c.total > 0)
    .map((c) => c.room / c.total);
  const scale = fits.length > 0 ? Math.max(0, Math.min(...fits)) : 0;

  const top = new Array<number>(itemColumn.length).fill(0);
  for (const col of columns) {
    const extent = col.reduce((s, i) => s + itemValue[i] * scale, 0) + gaps(col);
    let y = (height - extent) / 2;
    col.forEach((item, p) => {
      if (p > 0) y += gapBetween(col[p - 1], item);
      top[item] = y;
      y += itemValue[item] * scale;
    });
  }
  const nodes: PlacedNode[] = flow.nodes.map((n, i) => ({
    ...n,
    column: columnOf[i],
    x: columnX(columnOf[i]),
    y: top[i],
    width: nodeWidth,
    height: value[i] * scale,
    value: value[i],
    isSource: inflow[i] === 0,
    isTerminal: outflow[i] === 0,
  }));

  // Where each band leaves its source and enters its target, measured from the node's top. The
  // bands are ordered by the first item after (or last item before) the node on their way.
  const leaveAt = new Array<number>(flow.links.length).fill(0);
  const enterAt = new Array<number>(flow.links.length).fill(0);
  const nextItem = (k: number) => top[chain[k][1]];
  const previousItem = (k: number) => top[chain[k][chain[k].length - 2]];
  flow.nodes.forEach((_, i) => {
    const out = flow.links.flatMap((l, k) => (l.source === i ? [k] : [])).sort((a, b) => nextItem(a) - nextItem(b));
    const into = flow.links
      .flatMap((l, k) => (l.target === i ? [k] : []))
      .sort((a, b) => previousItem(a) - previousItem(b));
    let offset = 0;
    for (const k of out) {
      leaveAt[k] = offset;
      offset += flow.links[k].value * scale;
    }
    offset = 0;
    for (const k of into) {
      enterAt[k] = offset;
      offset += flow.links[k].value * scale;
    }
  });

  const links: PlacedLink[] = flow.links.map((l, k) => {
    const band = l.value * scale;
    const source = nodes[l.source];
    const target = nodes[l.target];
    return {
      ...l,
      sourceX: source.x + source.width,
      sourceY: source.y + leaveAt[k] + band / 2,
      targetX: target.x,
      targetY: target.y + enterAt[k] + band / 2,
      width: band,
      via: chain[k].slice(1, -1).map((item) => ({
        enterX: columnX(itemColumn[item]),
        exitX: columnX(itemColumn[item]) + nodeWidth,
        y: top[item] + band / 2,
      })),
    };
  });
  return { nodes, links };
}

/** SVG path of a link's centre line: a cubic curve from column to column, a straight run across
 *  each skipped column's room. */
export function linkPath(link: PlacedLink): string {
  const stops: LinkStop[] = [
    ...link.via,
    { enterX: link.targetX, exitX: link.targetX, y: link.targetY },
  ];
  let x = link.sourceX;
  let y = link.sourceY;
  let d = `M${x},${y}`;
  for (const stop of stops) {
    const midX = (x + stop.enterX) / 2;
    d += ` C${midX},${y} ${midX},${stop.y} ${stop.enterX},${stop.y}`;
    if (stop.exitX > stop.enterX) d += ` L${stop.exitX},${stop.y}`;
    x = stop.exitX;
    y = stop.y;
  }
  return d;
}
