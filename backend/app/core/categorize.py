import sqlite3
from collections import defaultdict
from collections.abc import Collection
from pathlib import Path
from typing import Any

from app.core.periods import partial_months
from app.db import connect, deposit_match_clause, euros, real_flow_clause, savings_accounts

UNBALANCED_TOLERANCE_CENTS = 1


def find_conflicts(conn: sqlite3.Connection) -> dict[int, list[tuple[int, str, int]]]:
    """Real-flow, non-manual operations matched by rules of 2+ different categories:
    {transaction_id: [(rule_id, pattern, category_id), ...]}, rules by id. Two rules on the same
    category are not a conflict. Only the most specific level counts: the rules of the operation's
    account when any matches, else the global ones (account_id NULL), so an account rule overriding
    a global one is no conflict."""
    rows = conn.execute(
        "SELECT t.id, r.id, r.pattern, r.category_id, r.account_id FROM transactions t "
        "JOIN label_rules r ON instr(t.libelle, r.pattern) > 0 "
        "AND (r.account_id IS NULL OR r.account_id = t.account_id) "
        f"WHERE t.category_manual = 0 AND {real_flow_clause('t.kind')} ORDER BY t.id, r.id"
    ).fetchall()
    matches: dict[int, list[tuple[int, str, int, str | None]]] = defaultdict(list)
    for transaction_id, *rule in rows:
        matches[transaction_id].append(tuple(rule))
    conflicts = {}
    for transaction_id, rules in matches.items():
        in_force = [r for r in rules if r[3] is not None] or rules
        if len({category_id for _, _, category_id, _ in in_force}) > 1:
            conflicts[transaction_id] = [
                (rule_id, pattern, category_id) for rule_id, pattern, category_id, _ in in_force
            ]
    return conflicts


def apply_rules(db_path: Path) -> None:
    """apply_rules_in on its own connection."""
    with connect(db_path) as conn:
        apply_rules_in(conn)


def apply_rules_in(conn: sqlite3.Connection) -> None:
    """Re-categorise all non-manual real-flow transactions from label_rules (transfers carry no category).

    Patterns are plain substrings matched case-sensitively against libelle
    (instr mirrors str.contains(regex=False)). The rules of an account come first and only touch its
    operations, then the global ones take what is left; within a level the matching rule of lowest id
    wins, except on a real-flow operation matched by rules of different categories at its level (a
    conflict, see find_conflicts): it stays uncategorised rather than pick a winner.
    """
    conn.execute("UPDATE transactions SET category_id = NULL, rule_id = NULL WHERE category_manual = 0")
    rules = conn.execute(
        "SELECT id, category_id, pattern, account_id FROM label_rules ORDER BY account_id IS NULL, id"
    ).fetchall()
    for rule_id, category_id, pattern, account_id in rules:
        conn.execute(
            "UPDATE transactions SET category_id = ?, rule_id = ? "
            f"WHERE category_manual = 0 AND {real_flow_clause()} AND category_id IS NULL "
            "AND instr(libelle, ?) > 0 AND (? IS NULL OR account_id = ?)",
            (category_id, rule_id, pattern, account_id, account_id),
        )
    conflicted = list(find_conflicts(conn))
    conn.executemany(
        "UPDATE transactions SET category_id = NULL, rule_id = NULL WHERE id = ?",
        [(transaction_id,) for transaction_id in conflicted],
    )


def uncategorized_balance(db_path: Path, month: str | None = None) -> dict[str, Any]:
    """Credit/debit sums of uncategorised, non-transfer transactions. Auto-paired
    transfers are excluded (kind='transfer'), so a residual difference now means a
    genuinely missing rule rather than an unmatched internal movement."""
    query = (
        "SELECT COUNT(*), COALESCE(SUM(credit_cents), 0), COALESCE(SUM(debit_cents), 0) "
        f"FROM transactions WHERE category_id IS NULL AND {real_flow_clause()}"
    )
    params: tuple = ()
    if month:
        query += " AND budget_month = ?"
        params = (month,)
    with connect(db_path) as conn:
        count, credit_cents, debit_cents = conn.execute(query, params).fetchone()
    difference_cents = credit_cents - debit_cents
    return {
        "count": count,
        "credit": euros(credit_cents),
        "debit": euros(debit_cents),
        "difference": euros(difference_cents),
        "balanced": abs(difference_cents) <= UNBALANCED_TOLERANCE_CENTS,
    }


def _node(category_id: int | None, name: str) -> dict[str, Any]:
    return {"id": category_id, "name": name, "credit": 0, "debit": 0, "balance": 0, "children": []}


def _synth_node(name: str) -> dict[str, Any]:
    """A derived (non-category) tree node - épargne/désépargne. Marked so the frontend
    renders it as a plain line (no transaction drill-down, unlike real category nodes)."""
    node = _node(None, name)
    node["synthetic"] = True
    return node


def _sum_children_cents(node: dict[str, Any]) -> None:
    for child in node["children"]:
        _sum_children_cents(child)
        node["credit"] += child["credit"]
        node["debit"] += child["debit"]


def _cents_to_euros(node: dict[str, Any]) -> None:
    node["balance"] = euros(node["credit"] - node["debit"])
    node["credit"] = euros(node["credit"])
    node["debit"] = euros(node["debit"])
    for child in node["children"]:
        _cents_to_euros(child)


def _finalize(node: dict[str, Any]) -> dict[str, Any]:
    """Sum children into parents (exact, in cents), then convert to euros."""
    _sum_children_cents(node)
    _cents_to_euros(node)
    return node


def category_tree(db_path: Path, month: str | None = None) -> dict[str, Any]:
    """Build the category tree (total -> top-level groups -> descendants) with per-node
    credit/debit sums for one budget month (or all months if None). Transfers are
    excluded. A node's own transactions count alongside its children's.

    Savings movements are surfaced as derived leaves per savings account: money saved as an
    outflow (debit) leaf under the 'Épargne' group, money withdrawn as an inflow (credit) leaf
    under the 'Déficit' group (both named after the account). Nets are bucketed per account-month
    (see _savings_net_cents): for a single month only one side is non-zero, but the all-months
    view can show both an Épargne and a Déficit leaf for the same account (total saved vs total
    dipped). An imported savings account (LIVRET) carries its account code for drill-down; an
    external one (the kids' Livret A) carries the libellé substring its deposits match instead,
    since those rows live on the checking account that funded them."""
    with connect(db_path) as conn:
        categories = conn.execute(
            "SELECT id, name, parent_id FROM categories ORDER BY parent_id, id"
        ).fetchall()
        query = (
            "SELECT category_id, COALESCE(SUM(credit_cents), 0), COALESCE(SUM(debit_cents), 0) "
            f"FROM transaction_parts WHERE category_id IS NOT NULL AND {real_flow_clause()}"
        )
        params: tuple = ()
        if month:
            query += " AND budget_month = ?"
            params = (month,)
        totals = {
            category_id: (credit, debit)
            for category_id, credit, debit in conn.execute(query + " GROUP BY category_id", params)
        }
        unc_query = (
            "SELECT COALESCE(SUM(credit_cents), 0), COALESCE(SUM(debit_cents), 0) "
            f"FROM transactions WHERE category_id IS NULL AND {real_flow_clause()}"
        )
        if month:
            unc_query += " AND budget_month = ?"
        unc_credit, unc_debit = conn.execute(unc_query, params).fetchone()
        savings_nets = _savings_net_cents(conn, month)

    nodes: dict[int, dict[str, Any]] = {}
    for category_id, name, _parent_id in categories:
        node = _node(category_id, name)
        node["credit"], node["debit"] = totals.get(category_id, (0, 0))
        nodes[category_id] = node

    root = _node(None, "total")
    for category_id, _name, parent_id in categories:
        if parent_id is None:
            root["children"].append(nodes[category_id])
        else:
            nodes[parent_id]["children"].append(nodes[category_id])

    unc = _node(None, "uncategorised")
    unc["credit"], unc["debit"] = unc_credit, unc_debit
    root["children"].append(unc)

    # Derived savings leaves. Money saved reads as an outflow (debit) under Épargne; money
    # withdrawn as an inflow (credit) under Déficit. Counted into the totals so the tree stays
    # exact. An account can show both leaves in the all-months view (saved some months, dipped
    # others) - the per-month bucketing in _savings_net_cents keeps the two sides separate.
    synthetic_groups: dict[str, dict[str, Any]] = {}

    def _parent_for(name: str) -> dict[str, Any]:
        """The existing top-level category node named `name`, else a single synthetic group
        appended to the root - so derived leaves share the real group when there is one."""
        cid = next((c for c, n, parent in categories if parent is None and n == name), None)
        if cid is not None:
            return nodes[cid]
        if name not in synthetic_groups:
            group = _synth_node(name)
            synthetic_groups[name] = group
            root["children"].append(group)
        return synthetic_groups[name]

    def _drill(leaf: dict[str, Any], code: str, pattern: str | None) -> None:
        # External accounts (kids) have no rows of their own - their deposits live on the
        # checking account, found by libellé. Imported accounts drill down by account code.
        if pattern:
            leaf["libelle_match"] = pattern
        else:
            leaf["account_id"] = code

    for code, label, pattern, epargne_cents, desepargne_cents in savings_nets:
        if epargne_cents > 0:
            leaf = _synth_node(label)
            leaf["debit"] = epargne_cents
            _drill(leaf, code, pattern)
            _parent_for("Épargne")["children"].append(leaf)
        if desepargne_cents > 0:
            leaf = _synth_node(label)
            leaf["credit"] = desepargne_cents
            _drill(leaf, code, pattern)
            _parent_for("Déficit")["children"].append(leaf)

    return _finalize(root)


def income_and_expenses(db_path: Path, month: str | None = None) -> tuple[float, float]:
    """(income, expenses) in euros for one budget month (or all months). Income sums
    credits of kind='income', expenses sum debits of kind='expense'; transfers are
    excluded. Both totals span categorised and uncategorised transactions alike."""
    where = "kind = 'income'"
    where_exp = "kind = 'expense'"
    params: tuple = ()
    if month:
        where += " AND budget_month = ?"
        where_exp += " AND budget_month = ?"
        params = (month,)
    with connect(db_path) as conn:
        income_cents = conn.execute(
            f"SELECT COALESCE(SUM(credit_cents), 0) FROM transactions WHERE {where}", params
        ).fetchone()[0]
        expense_cents = conn.execute(
            f"SELECT COALESCE(SUM(debit_cents), 0) FROM transactions WHERE {where_exp}", params
        ).fetchone()[0]
    return euros(income_cents), euros(expense_cents)


def monthly_totals(db_path: Path) -> list[dict[str, Any]]:
    """Per-budget-month totals (euros), oldest first, for trend/comparison.

    income/expenses use the same definition as income_and_expenses (income = Σ credits of
    kind='income', expenses = Σ debits of kind='expense'; transfers excluded). epargne/desepargne are the per-month savings nets
    (see _savings_by_month), and reste = income − expenses − epargne + desepargne - the savings-inclusive leftover that
    matches the Dashboard 'reste' and the balance-tree total for that month."""
    query = (
        "SELECT budget_month, "
        "COALESCE(SUM(CASE WHEN kind = 'income' THEN credit_cents ELSE 0 END), 0), "
        "COALESCE(SUM(CASE WHEN kind = 'expense' THEN debit_cents ELSE 0 END), 0) "
        "FROM transactions GROUP BY budget_month ORDER BY budget_month"
    )
    with connect(db_path) as conn:
        rows = conn.execute(query).fetchall()
        savings = _savings_by_month(conn)
    result: list[dict[str, Any]] = []
    for month, income_cents, expense_cents in rows:
        epargne_cents, desepargne_cents = savings.get(month, (0, 0))
        result.append(
            {
                "month": month,
                "income": euros(income_cents),
                "expenses": euros(expense_cents),
                "epargne": euros(epargne_cents),
                "desepargne": euros(desepargne_cents),
                "reste": euros(income_cents - expense_cents - epargne_cents + desepargne_cents),
            }
        )
    return result


# Top-level groups of the derived savings leaves. A target on SAVINGS_GROUP itself is the household's
# monthly savings goal (a floor, not a cap); nothing below them, nor DEFICIT_GROUP, takes a target.
SAVINGS_GROUP = "Épargne"
DEFICIT_GROUP = "Déficit"
# The top-level group whose net average month is the budget's reference income (not rent received,
# refunds or savings withdrawn).
INCOME_GROUP = "Revenus"


def budget_status(db_path: Path, month: str | None = None, n_months: int = 1) -> dict[str, Any]:
    """Spending vs budget targets (euros) for one budget month, or all months when `month` is None
    (targets are then multiplied by `n_months`, the number of budget months covered).

    A target is a monthly cap on a category's *net* spending: Σdebit − Σcredit of the real flows
    of the category and everything below it (a leaf: its own; a group: its whole subtree; a refund
    lowers it; transfers are excluded). A branch holds at most one target. Only targeted categories
    count, so an untargeted income leaf (Salaire under Fixe) never offsets a group. Targeted
    categories are grouped under their top-level category (deeper ones flattened: the name is the
    path below the group, kept in `leaves`); a group's target/actual is the sum of its targeted
    categories, and a targeted top-level category is a group of its own with no leaves. Groups and
    leaves are ordered by actual/target, overruns first. `untargeted` sums the kind='expense'
    debits outside any targeted category (uncategorised included) - the spending no target
    covers."""
    with connect(db_path) as conn:
        categories = {
            cid: (name, parent_id, target)
            for cid, name, parent_id, target in conn.execute(
                "SELECT id, name, parent_id, budget_target_cents FROM categories"
            )
        }
        month_clause = " AND budget_month = ?" if month else ""
        params: tuple = (month,) if month else ()
        nets = conn.execute(
            "SELECT category_id, COALESCE(SUM(debit_cents), 0) - COALESCE(SUM(credit_cents), 0) "
            f"FROM transaction_parts WHERE category_id IS NOT NULL AND {real_flow_clause()}{month_clause} "
            "GROUP BY category_id",
            params,
        ).fetchall()
        expenses = conn.execute(
            "SELECT category_id, COALESCE(SUM(debit_cents), 0) FROM transaction_parts "
            f"WHERE kind = 'expense'{month_clause} GROUP BY category_id",
            params,
        ).fetchall()

    def lineage(cid: int) -> list[int]:
        chain = [cid]
        while categories[chain[-1]][1] is not None:
            chain.append(categories[chain[-1]][1])
        return list(reversed(chain))  # top-level first

    def holder(cid: int | None) -> int | None:
        """The targeted category covering `cid` (itself or its nearest targeted ancestor). The savings
        goal (target of the top-level Épargne) is a floor, not a spending cap: it covers nothing."""
        while cid is not None:
            name, parent_id, target = categories[cid]
            if target is not None and not (parent_id is None and name == SAVINGS_GROUP):
                return cid
            cid = parent_id
        return None

    actuals: dict[int, int] = {}
    for cid, net in nets:
        if (h := holder(cid)) is not None:
            actuals[h] = actuals.get(h, 0) + net
    untargeted_cents = sum(debit for cid, debit in expenses if holder(cid) is None)

    groups: dict[int, dict[str, Any]] = {}
    savings_target = None
    for cid, (_name, _parent, target) in categories.items():
        if target is None:
            continue
        chain = lineage(cid)
        top = chain[0]
        if categories[top][0] in (SAVINGS_GROUP, DEFICIT_GROUP):
            if cid == top and categories[top][0] == SAVINGS_GROUP:
                savings_target = target  # the savings goal: not a spending cap
            continue
        group = groups.setdefault(
            top, {"id": top, "name": categories[top][0], "target": 0, "actual": 0, "leaves": []}
        )
        leaf_target, leaf_actual = target * n_months, actuals.get(cid, 0)
        group["target"] += leaf_target
        group["actual"] += leaf_actual
        if cid != top:
            name = " / ".join(categories[c][0] for c in chain[1:])
            group["leaves"].append({"id": cid, "name": name, "target": leaf_target, "actual": leaf_actual})

    def order(item: dict[str, Any]) -> tuple:
        # A zero target (no budget month yet) cannot rank by ratio: keep it last.
        ratio = item["actual"] / item["target"] if item["target"] else 0
        return (-ratio, item["name"])

    ordered = sorted(groups.values(), key=order)
    for group in ordered:
        group["leaves"].sort(key=order)
        for leaf in group["leaves"]:
            leaf["target"], leaf["actual"] = euros(leaf["target"]), euros(leaf["actual"])
    total_target = sum(g["target"] for g in ordered)
    total_actual = sum(g["actual"] for g in ordered)
    for group in ordered:
        group["target"], group["actual"] = euros(group["target"]), euros(group["actual"])
    return {
        "months": n_months,
        "target": euros(total_target),
        "actual": euros(total_actual),
        "untargeted": euros(untargeted_cents),
        "savings_target": euros(savings_target * n_months) if savings_target is not None else None,
        "groups": ordered,
    }


def averaging_window(months: list[str], n_months: int | None, partial: Collection[str] = ()) -> list[str]:
    """The complete budget months to average, oldest first: the last `n_months` (all when None) of
    `months` (sorted) before the latest one, which is still filling until the next paycheck opens
    a newer month, leaving out the `partial` ones (an account had not started, see
    periods.partial_months)."""
    complete = [m for m in months[:-1] if m not in partial]
    if n_months is None:
        return complete
    return complete[-n_months:] if n_months > 0 else []


def category_averages(db_path: Path, n_months: int | None = None, month: str | None = None) -> dict[str, Any]:
    """Average monthly spending and income (euros) per category over the complete, non-partial budget months of
    `averaging_window`, plus the values of the displayed `month` (None: no comparison) for the gaps.

    Each real leaf takes one side from its net over the whole window (a one-off refund month never
    turns a spending leaf into income): net debit -> `expenses` (debits − credits), net credit ->
    `income` (credits − debits); a leaf without net over the window takes its side from `month`.
    Its counter-side flows (refunds on a spending leaf, debits on an income leaf) go to `offset`,
    so Σ group expenses + uncategorised debits + offset = the Dépenses card average, and likewise
    for income. Groups sum their leaves (in cents, divided once); `target` is a category's own
    monthly target, else (a group) the Σ of its children's. The uncategorised bucket is gross on both sides.
    Savings are the derived per-account nets bucketed per month (see _savings_by_month), averaged
    the same way, and `totals` the averages of monthly_totals over the window. Transfers excluded."""
    with connect(db_path) as conn:
        all_months = [
            m for (m,) in conn.execute("SELECT DISTINCT budget_month FROM transactions ORDER BY budget_month")
        ]
        window = set(averaging_window(all_months, n_months, partial_months(conn)))
        categories = conn.execute(
            "SELECT id, name, parent_id, budget_target_cents FROM categories ORDER BY parent_id, id"
        ).fetchall()
        flows = conn.execute(
            "SELECT category_id, budget_month, COALESCE(SUM(credit_cents), 0), COALESCE(SUM(debit_cents), 0) "
            f"FROM transaction_parts WHERE {real_flow_clause()} GROUP BY category_id, budget_month"
        ).fetchall()
        savings_rows = [
            (code, label, _savings_month_nets(conn, code, pattern, None))
            for code, label, pattern in savings_accounts(conn)
        ]
    count = len(window)

    def avg(cents: int) -> float:
        return round(cents / count / 100, 2) if count else 0.0

    def shown(cents: int) -> float | None:
        return euros(cents) if month else None

    # category_id (None = uncategorised) -> [window credit, window debit, month credit, month debit]
    sums: dict[int | None, list[int]] = {}
    for category_id, bm, credit, debit in flows:
        acc = sums.setdefault(category_id, [0, 0, 0, 0])
        if bm in window:
            acc[0] += credit
            acc[1] += debit
        if bm == month:
            acc[2] += credit
            acc[3] += debit

    children: dict[int | None, list[int]] = {}
    for category_id, _name, parent_id, _target in categories:
        children.setdefault(parent_id, []).append(category_id)
    info = {category_id: (name, target) for category_id, name, _parent, target in categories}
    offset = [0, 0]  # window, month

    def build(category_id: int) -> dict[str, Any]:
        """Node in cents: [expenses, income, month expenses, month income], target, children."""
        name, target = info[category_id]
        kids = [build(child) for child in children.get(category_id, [])]
        if kids:
            values = [sum(kid["values"][i] for kid in kids) for i in range(4)]
            targets = [kid["target"] for kid in kids if kid["target"] is not None]
            if target is None and targets:  # one target per branch: its own, else Σ of its children's
                target = sum(targets)
        else:
            wc, wd, mc, md = sums.get(category_id, [0, 0, 0, 0])
            income_side = wc > wd or (wc == wd and mc > md)
            if income_side:
                values = [0, wc - wd, 0, mc - md]
                offset[0] += wd
                offset[1] += md
            else:
                values = [wd - wc, 0, md - mc, 0]
                offset[0] += wc
                offset[1] += mc
        return {"id": category_id, "name": name, "values": values, "target": target, "children": kids}

    def to_euros(node: dict[str, Any]) -> dict[str, Any]:
        expenses, income, month_expenses, month_income = node.pop("values")
        node["children"] = sorted(
            (to_euros(kid) for kid in node["children"]),
            key=lambda kid: (-max(kid["expenses"], kid["income"]), kid["name"]),
        )
        target = node["target"]
        return {
            **node,
            "expenses": avg(expenses),
            "income": avg(income),
            "month_expenses": shown(month_expenses),
            "month_income": shown(month_income),
            "target": euros(target) if target is not None else None,
        }

    root = to_euros(
        {
            "id": None,
            "name": "",
            "values": [0] * 4,
            "target": None,
            "children": [build(c) for c in children.get(None, [])],
        }
    )
    unc_wc, unc_wd, unc_mc, unc_md = sums.get(None, [0, 0, 0, 0])

    savings = []
    for code, label, nets in savings_rows:
        # [window saved, window withdrawn, month saved, month withdrawn], bucketed per month by sign
        acc = [0, 0, 0, 0]
        for bm, net in nets:
            for base, included in ((0, bm in window), (2, bm == month)):
                if included:
                    acc[base if net > 0 else base + 1] += abs(net)
        if any(acc):
            savings.append(
                {
                    "account_id": code,
                    "name": label,
                    "epargne": avg(acc[0]),
                    "desepargne": avg(acc[1]),
                    "month_epargne": shown(acc[2]),
                    "month_desepargne": shown(acc[3]),
                }
            )

    history = [h for h in monthly_totals(db_path) if h["month"] in window]
    totals = {
        key: round(sum(h[key] for h in history) / count, 2) if count else 0.0
        for key in ("income", "expenses", "epargne", "desepargne", "reste")
    }
    ordered = sorted(window)
    return {
        "months": count,
        "first_month": ordered[0] if ordered else None,
        "last_month": ordered[-1] if ordered else None,
        "current_month": all_months[-1] if all_months else None,
        "month": month,
        "totals": totals,
        "groups": root["children"],
        "uncategorized": {
            "expenses": avg(unc_wd),
            "income": avg(unc_wc),
            "month_expenses": shown(unc_md),
            "month_income": shown(unc_mc),
        },
        "offset": {"value": avg(offset[0]), "month_value": shown(offset[1])},
        "savings": savings,
    }


def transfers_summary(db_path: Path, month: str | None = None) -> dict[str, Any]:
    """Count and total (euros) of auto-paired internal transfers for the month. Single-legged
    external-savings deposits (transfer_group_id IS NULL) are excluded - they aren't internal
    movements between two of our accounts."""
    query = (
        "SELECT COUNT(*), COALESCE(SUM(debit_cents), 0) FROM transactions "
        "WHERE kind = 'transfer' AND debit_cents > 0 AND transfer_group_id IS NOT NULL"
    )
    params: tuple = ()
    if month:
        query += " AND budget_month = ?"
        params = (month,)
    with connect(db_path) as conn:
        count, total_cents = conn.execute(query, params).fetchone()
    return {"count": count, "total": euros(total_cents)}


def _savings_net_cents(conn, month: str | None) -> list[tuple[str, str, str | None, int, int]]:
    """(code, label, deposit_pattern, epargne_cents, desepargne_cents) per `type='savings'`
    account. The net is computed per budget-month, then bucketed by sign: epargne_cents sums the
    months with a positive net (money saved), desepargne_cents sums |net| of the negative months
    (money dipped into). For a single `month` only one bucket is non-zero; for `month=None` an
    account can have both (saved some months, withdrew others) - that is what makes the
    all-months view surface a désépargne it would otherwise net away.

    An imported account (deposit_pattern NULL, e.g. LIVRET): per-month net = Σcredit − Σdebit on
    its own rows (any kind - a paired transfer leg, interest, …; credit in = saving). An external
    account (deposit_pattern set, the kids' Livret A): per-month net = Σdebit − Σcredit of the
    checking-account rows whose libellé contains the pattern, any case (a debit out = a deposit to savings).
    Accounts with no movement are omitted."""
    results: list[tuple[str, str, str | None, int, int]] = []
    for code, label, pattern in savings_accounts(conn):
        epargne = desepargne = 0
        for _bm, net in _savings_month_nets(conn, code, pattern, month):
            if net > 0:
                epargne += net
            elif net < 0:
                desepargne += -net
        if epargne or desepargne:
            results.append((code, label, pattern, epargne, desepargne))
    return results


def _savings_month_nets(conn, code: str, pattern: str | None, month: str | None) -> list[tuple[str, int]]:
    """[(budget_month, net_cents)] for one savings account (net > 0 = money saved that month).
    An imported account (pattern NULL) nets its own rows' Σcredit − Σdebit; an external one
    (pattern set, the kids' Livret A) nets the funding checking-account rows' Σdebit − Σcredit
    matched by libellé. Restricted to `month` when given."""
    if pattern:
        query = (
            "SELECT budget_month, COALESCE(SUM(debit_cents), 0) - COALESCE(SUM(credit_cents), 0) "
            f"FROM transactions WHERE {deposit_match_clause()}"
        )
        params: list = [pattern]
    else:
        query = (
            "SELECT budget_month, COALESCE(SUM(credit_cents), 0) - COALESCE(SUM(debit_cents), 0) "
            "FROM transactions WHERE account_id = ?"
        )
        params = [code]
    if month:
        query += " AND budget_month = ?"
        params.append(month)
    query += " GROUP BY budget_month"
    return conn.execute(query, params).fetchall()


def _savings_by_month(conn) -> dict[str, tuple[int, int]]:
    """budget_month -> (epargne_cents, desepargne_cents) aggregated across all savings accounts,
    bucketed per account-month by sign so a month nets to money-saved vs money-dipped (mirrors
    _savings_net_cents but keyed by month, for the trend series)."""
    out: dict[str, list[int]] = {}
    for code, _label, pattern in savings_accounts(conn):
        for bm, net in _savings_month_nets(conn, code, pattern, None):
            bucket = out.setdefault(bm, [0, 0])
            if net > 0:
                bucket[0] += net
            elif net < 0:
                bucket[1] += -net
    return {bm: (e, d) for bm, (e, d) in out.items()}
