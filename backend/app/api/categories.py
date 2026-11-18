import sqlite3

from fastapi import APIRouter, HTTPException, Response

from app.api.deps import DbPath
from app.core.categorize import DEFICIT_GROUP, SAVINGS_GROUP, apply_rules_in, averaging_window
from app.core.config_export import category_paths, csv_text
from app.core.periods import partial_months, recompute_budget_months_in
from app.db import connect, euros, real_flow_clause, to_cents
from app.schemas import CategoryIn, CategoryMoveIn, CategoryOut, CategoryTargetIn

router = APIRouter(prefix="/api/categories", tags=["categories"])


def csv_response(rows: list[list], header: list[str], filename: str) -> Response:
    """A CSV download (see core.config_export.csv_text)."""
    return Response(
        content=csv_text(header, rows).encode("utf-8-sig"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _load_all(conn) -> list[CategoryOut]:
    paths = category_paths(conn)
    rows = conn.execute(
        "SELECT c.id, c.name, c.parent_id, c.budget_target_cents, COUNT(r.id) "
        "FROM categories c LEFT JOIN label_rules r ON r.category_id = c.id "
        "GROUP BY c.id"
    ).fetchall()
    out = [
        CategoryOut(
            id=category_id,
            name=name,
            parent_id=parent_id,
            path=paths[category_id],
            is_root=parent_id is None,
            rule_count=rule_count,
            budget_target=euros(target_cents) if target_cents is not None else None,
        )
        for category_id, name, parent_id, target_cents, rule_count in rows
    ]
    return sorted(out, key=lambda c: c.path)


def _name(conn, category_id: int) -> str:
    return conn.execute("SELECT name FROM categories WHERE id = ?", (category_id,)).fetchone()[0]


def reject_group_target(conn, category_id: int) -> None:
    """Leaf-only assignment: raise 422 if `category_id` is an existing non-leaf (has children).

    Unknown ids are left to the caller's existence / FK handling.
    """
    child = conn.execute("SELECT 1 FROM categories WHERE parent_id = ?", (category_id,)).fetchone()
    if child:
        name = _name(conn, category_id)
        raise HTTPException(422, detail=[f"« {name} » est un groupe : choisissez une de ses sous-catégories"])


def reject_populated_parent(conn, parent_id: int | None) -> None:
    """Keep the leaf-only invariant: refuse to nest a child under a category that already
    has transactions or rules attached directly (it would become a group carrying them)."""
    if parent_id is None:
        return
    has_tx = conn.execute("SELECT 1 FROM transaction_parts WHERE category_id = ?", (parent_id,)).fetchone()
    has_rule = conn.execute("SELECT 1 FROM label_rules WHERE category_id = ?", (parent_id,)).fetchone()
    if has_tx or has_rule:
        raise HTTPException(
            422,
            detail=[
                f"« {_name(conn, parent_id)} » a déjà des opérations ou des règles : "
                "créez-y d’abord une sous-catégorie, qui les reprendra"
            ],
        )


def _targeted_ancestor(conn, category_id: int | None) -> str | None:
    """The name of `category_id` or of its nearest ancestor holding a budget target, if any."""
    while category_id is not None:
        parent_id, name, target = conn.execute(
            "SELECT parent_id, name, budget_target_cents FROM categories WHERE id = ?", (category_id,)
        ).fetchone()
        if target is not None:
            return name
        category_id = parent_id
    return None


def _reject_non_spending_target(conn, category: CategoryOut) -> None:
    """Targets cap spending: refuse one on income (a subtree whose real flows over the last 12
    complete budget months are net credit), inside Déficit, or below Épargne (the Épargne group's
    own target is the savings goal)."""
    top = category.path.split(" / ")[0]
    if top == DEFICIT_GROUP or (top == SAVINGS_GROUP and not category.is_root):
        raise HTTPException(
            422,
            detail=[
                f"Pas d’objectif sur « {category.path} » : l’objectif d’épargne se fixe sur « {SAVINGS_GROUP} »"
            ],
        )
    if top == SAVINGS_GROUP:
        return
    months = [
        m for (m,) in conn.execute("SELECT DISTINCT budget_month FROM transactions ORDER BY budget_month")
    ]
    window = averaging_window(months, 12, partial_months(conn))
    if not window:
        return
    marks = ",".join("?" * len(window))
    debit, credit = conn.execute(
        "WITH RECURSIVE sub(id) AS (SELECT ? UNION ALL SELECT c.id FROM categories c JOIN sub s ON c.parent_id = s.id) "
        "SELECT COALESCE(SUM(debit_cents), 0), COALESCE(SUM(credit_cents), 0) FROM transaction_parts "
        f"WHERE category_id IN (SELECT id FROM sub) AND {real_flow_clause()} AND budget_month IN ({marks})",
        (category.id, *window),
    ).fetchone()
    if credit > debit:
        raise HTTPException(
            422,
            detail=[f"« {category.name} » est un revenu : un objectif plafonne une dépense, pas un revenu"],
        )


def _has_targeted_descendant(conn, category_id: int) -> bool:
    """Whether a category strictly below `category_id` holds a budget target."""
    return (
        conn.execute(
            "WITH RECURSIVE below(id) AS (SELECT id FROM categories WHERE parent_id = ? "
            "UNION ALL SELECT c.id FROM categories c JOIN below b ON c.parent_id = b.id) "
            "SELECT 1 FROM categories WHERE id IN (SELECT id FROM below) AND budget_target_cents IS NOT NULL",
            (category_id,),
        ).fetchone()
        is not None
    )


def _get_one(conn, category_id: int) -> CategoryOut:
    for category in _load_all(conn):
        if category.id == category_id:
            return category
    raise HTTPException(404, detail=[f"Catégorie {category_id} introuvable"])


@router.get("")
def list_categories(db_path: DbPath) -> list[CategoryOut]:
    with connect(db_path) as conn:
        return _load_all(conn)


@router.post("", status_code=201)
def create_category(category: CategoryIn, db_path: DbPath) -> CategoryOut:
    with connect(db_path) as conn:
        try:
            cur = conn.execute(
                "INSERT INTO categories (name, parent_id) VALUES (?, ?)",
                (category.name, category.parent_id),
            )
        except sqlite3.IntegrityError as exc:
            raise HTTPException(
                409,
                detail=[
                    f"« {category.name} » existe déjà à cet endroit, ou la catégorie parente est introuvable"
                ],
            ) from exc
        child_id = cur.lastrowid
        # Subdivide: a populated leaf hands its direct rules + transactions down to the new child,
        # so the parent becomes a clean group (the leaf-only invariant is preserved). For a parent
        # that was already a group these touch 0 rows, so this is a no-op there.
        moved = 0
        if category.parent_id is not None:
            moved += conn.execute(
                "UPDATE label_rules SET category_id = ? WHERE category_id = ?",
                (child_id, category.parent_id),
            ).rowcount
            moved += conn.execute(
                "UPDATE transactions SET category_id = ? WHERE category_id = ?",
                (child_id, category.parent_id),
            ).rowcount
            conn.execute(  # 2nd parts follow, like the operations
                "UPDATE transaction_splits SET category_id = ? WHERE category_id = ?",
                (child_id, category.parent_id),
            )
            # A budget target stays on the parent: a group's target covers its whole subtree.
        if moved:
            apply_rules_in(conn)  # re-derive non-manual rows through the moved rules → child
        return _get_one(conn, child_id)


@router.put("/{category_id}")
def update_category(category_id: int, category: CategoryIn, db_path: DbPath) -> CategoryOut:
    with connect(db_path) as conn:
        # Reject cycles: the new parent must not be the category itself or one of its descendants.
        current: int | None = category.parent_id
        while current is not None:
            if current == category_id:
                raise HTTPException(
                    422,
                    detail=[
                        "Une catégorie ne peut pas être déplacée sous elle-même ni sous une de ses sous-catégories"
                    ],
                )
            row = conn.execute("SELECT parent_id FROM categories WHERE id = ?", (current,)).fetchone()
            if row is None:
                raise HTTPException(422, detail=[f"Catégorie {category.parent_id} introuvable"])
            current = row[0]
        reject_populated_parent(conn, category.parent_id)
        # One target per branch: a targeted subtree can't move under a targeted category.
        holder = _targeted_ancestor(conn, category.parent_id)
        if holder is not None and (
            conn.execute(
                "SELECT 1 FROM categories WHERE id = ? AND budget_target_cents IS NOT NULL", (category_id,)
            ).fetchone()
            or _has_targeted_descendant(conn, category_id)
        ):
            raise HTTPException(
                422,
                detail=[
                    f"« {holder} » a déjà un objectif, qui couvrirait « {category.name} » : "
                    "retirez l’un des objectifs d’abord"
                ],
            )
        try:
            cur = conn.execute(
                "UPDATE categories SET name = ?, parent_id = ? WHERE id = ?",
                (category.name, category.parent_id, category_id),
            )
        except sqlite3.IntegrityError as exc:
            raise HTTPException(409, detail=[f"« {category.name} » existe déjà à cet endroit"]) from exc
        if cur.rowcount == 0:
            raise HTTPException(404, detail=[f"Catégorie {category_id} introuvable"])
        return _get_one(conn, category_id)


def _missing(conn, table: str, ids: list[int]) -> list[int]:
    marks = ",".join("?" * len(ids))
    found = {row[0] for row in conn.execute(f"SELECT id FROM {table} WHERE id IN ({marks})", ids)}
    return [i for i in ids if i not in found]


@router.post("/{category_id}/move", status_code=204)
def move_to_category(category_id: int, move: CategoryMoveIn, db_path: DbPath) -> None:
    """Move rules and manual assignments into the leaf `category_id` (the Catégories page, and its
    undo). A rule takes every operation it classifies along; a manual operation keeps its note.
    Everything is checked before anything moves."""
    rule_ids = sorted(set(move.rule_ids))
    tx_ids = sorted(set(move.transaction_ids))
    if not rule_ids and not tx_ids:
        raise HTTPException(422, detail=["Rien à déplacer : cochez au moins une règle ou une opération"])
    with connect(db_path) as conn:
        _get_one(conn, category_id)  # 404 first
        reject_group_target(conn, category_id)
        if rule_ids and (missing := _missing(conn, "label_rules", rule_ids)):
            raise HTTPException(404, detail=[f"Règles introuvables : {', '.join(map(str, missing))}"])
        if tx_ids:
            if missing := _missing(conn, "transactions", tx_ids):
                raise HTTPException(404, detail=[f"Opérations introuvables : {', '.join(map(str, missing))}"])
            marks = ",".join("?" * len(tx_ids))
            automatic = [
                row[0]
                for row in conn.execute(
                    f"SELECT id FROM transactions WHERE id IN ({marks}) AND category_manual = 0", tx_ids
                )
            ]
            if automatic:
                raise HTTPException(
                    422,
                    detail=[
                        "Seules les opérations classées à la main se déplacent : "
                        f"{', '.join(map(str, automatic))} suivent leur règle"
                    ],
                )
            # A moved operation goes whole into the target: its split (if any) is dropped.
            conn.execute(f"DELETE FROM transaction_splits WHERE transaction_id IN ({marks})", tx_ids)
            conn.execute(
                f"UPDATE transactions SET category_id = ? WHERE id IN ({marks})", (category_id, *tx_ids)
            )
        if rule_ids:
            marks = ",".join("?" * len(rule_ids))
            conn.execute(
                f"UPDATE label_rules SET category_id = ? WHERE id IN ({marks})", (category_id, *rule_ids)
            )
            # The income-anchor test ignores the category, so budget months don't move.
            apply_rules_in(conn)


@router.put("/{category_id}/target")
def set_category_target(category_id: int, target: CategoryTargetIn, db_path: DbPath) -> CategoryOut:
    """Set (euros, > 0) or clear (null) a category's monthly budget target. A leaf's covers its
    own operations, a group's its whole subtree; one target per branch, so setting one is refused
    (422) under a targeted category or above a targeted sub-category."""
    with connect(db_path) as conn:
        category = _get_one(conn, category_id)  # 404 first
        cents = to_cents(target.budget_target) if target.budget_target is not None else None
        if cents is not None and cents <= 0:
            raise HTTPException(422, detail=["Un objectif doit valoir au moins 0,01 €"])
        if cents is not None:
            _reject_non_spending_target(conn, category)
            holder = _targeted_ancestor(conn, category.parent_id)
            if holder is not None:
                raise HTTPException(
                    422,
                    detail=[f"« {holder} » a déjà un objectif, qui couvre « {category.name} »"],
                )
            if _has_targeted_descendant(conn, category_id):
                raise HTTPException(
                    422,
                    detail=[
                        f"Des sous-catégories de « {category.name} » ont déjà un objectif : "
                        "retirez-les d’abord"
                    ],
                )
        conn.execute("UPDATE categories SET budget_target_cents = ? WHERE id = ?", (cents, category_id))
        return _get_one(conn, category_id)


@router.delete("/{category_id}", status_code=204)
def delete_category(category_id: int, db_path: DbPath) -> None:
    with connect(db_path) as conn:
        child = conn.execute("SELECT id FROM categories WHERE parent_id = ?", (category_id,)).fetchone()
        if child:
            raise HTTPException(
                409, detail=["Cette catégorie a des sous-catégories : supprimez-les ou déplacez-les d’abord"]
            )
        row = conn.execute("SELECT parent_id FROM categories WHERE id = ?", (category_id,)).fetchone()
        if row is None:
            raise HTTPException(404, detail=[f"Catégorie {category_id} introuvable"])
        parent_id = row[0]
        siblings = (
            conn.execute("SELECT COUNT(*) FROM categories WHERE parent_id = ?", (parent_id,)).fetchone()[0]
            if parent_id is not None
            else 0
        )
        if parent_id is not None and siblings == 1:
            # Last child: roll its rules + manual transactions up to the parent, which becomes a leaf
            # again. Non-manual rows are released by the FK below and re-derived by apply_rules through
            # the rules now on the parent. (Inverse of the subdivide migration.)
            conn.execute(
                "UPDATE label_rules SET category_id = ? WHERE category_id = ?", (parent_id, category_id)
            )
            conn.execute(
                "UPDATE transactions SET category_id = ? WHERE category_id = ? AND category_manual = 1",
                (parent_id, category_id),
            )
            conn.execute(
                "UPDATE transaction_splits SET category_id = ? WHERE category_id = ?",
                (parent_id, category_id),
            )
            # Its target too (one per branch: the parent holds one only if the child has none).
            conn.execute(
                "UPDATE categories SET budget_target_cents = COALESCE("
                "(SELECT budget_target_cents FROM categories WHERE id = ?), budget_target_cents) WHERE id = ?",
                (category_id, parent_id),
            )
        else:
            # Drop: transactions fall back to auto + uncategorised; rules cascade-delete with the row.
            # A split whose 1st part was here goes with it (a split row keeps a 1st category); one
            # whose 2nd part was here is removed by the FK cascade, the operation staying whole.
            conn.execute(
                "DELETE FROM transaction_splits WHERE transaction_id IN "
                "(SELECT id FROM transactions WHERE category_id = ?)",
                (category_id,),
            )
            conn.execute("UPDATE transactions SET category_manual = 0 WHERE category_id = ?", (category_id,))
        conn.execute(
            "DELETE FROM categories WHERE id = ?", (category_id,)
        )  # FK: tx -> NULL, remaining rules cascade
        apply_rules_in(conn)
        recompute_budget_months_in(conn)  # a cascaded rule may have been an income anchor
