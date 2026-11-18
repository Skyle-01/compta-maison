"""Loaders for the self-contained config/taxonomy CSVs (accounts, transfer markers, categories,
rules, manual overrides): the format of data/, config/, the Catégories page exports and the
backups/<ts>/ snapshots. Used by reset_db.py, the one rebuild CLI, on a database it has already
initialised.
"""

import csv
import sqlite3
from datetime import date
from pathlib import Path

from app.core.config_export import PATH_SEP
from app.core.recompute import recompute_all
from app.db import (
    ACCOUNT_COLORS,
    ACCOUNT_TYPES,
    claim_names,
    connect,
    replace_transfer_markers,
    set_account_color,
    set_account_start_date,
    to_cents,
    upsert_accounts,
)

ALIAS_SEP = "|"


def _read_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return [
            {k: (v or "").strip() for k, v in row.items()} for row in csv.DictReader(handle, delimiter=";")
        ]


def import_accounts(conn, rows: list[dict]) -> int:
    """Upsert accounts from accounts.csv rows; returns how many were loaded.

    Columns: code;label;type;sort_order;deposit_pattern;aliases;start_date;color (other columns are ignored).
    `start_date` (optional, ISO date) is the account's own cutoff: rows valued earlier are not imported.
    `color` (optional) is a palette name (db.ACCOUNT_COLORS); empty = the default by position.
    `type` is checking|savings; `deposit_pattern` (optional) marks an external savings account;
    `aliases` is a `|`-separated list of the account's other names, besides its label: the account
    part of a statement filename, a former bank name seen in transfer labels (see db.account_names).
    The code itself is always an alias. A name may designate one account only."""
    accounts: list[tuple] = []
    aliases: list[tuple[str, str]] = []
    start_dates: dict[str, date | None] = {}
    colors: dict[str, str | None] = {}
    owner: dict[str, str] = {}  # every name (code, label, alias), uppercased -> its account
    for line_no, row in enumerate(rows, start=2):
        code = row["code"].upper()
        if not code:
            continue
        try:
            start_dates[code] = date.fromisoformat(row["start_date"]) if row.get("start_date") else None
        except ValueError:
            raise ValueError(
                f"accounts.csv line {line_no}: start_date must be an ISO date (2026-08-28), got {row['start_date']!r}"
            ) from None
        color = row.get("color") or None
        if color is not None and color not in ACCOUNT_COLORS:
            raise ValueError(
                f"accounts.csv line {line_no}: color must be one of {ACCOUNT_COLORS}, got {color!r}"
            )
        colors[code] = color
        if row["type"] not in ACCOUNT_TYPES:
            raise ValueError(
                f"accounts.csv line {line_no}: type must be one of {ACCOUNT_TYPES}, got {row['type']!r}"
            )
        accounts.append(
            (
                code,
                row["label"] or code,
                row["type"],
                int(row["sort_order"]) if row.get("sort_order") else 0,
                row.get("deposit_pattern") or None,
            )
        )
        names = [code] + [a.strip() for a in (row.get("aliases") or "").split(ALIAS_SEP)]
        clash = claim_names(owner, code, [*names, row["label"]])
        if clash:
            raise ValueError(f"accounts.csv line {line_no}: {clash[0]!r} already names account {clash[1]}")
        aliases.extend((name, code) for name in names if name)
    upsert_accounts(conn, accounts, aliases)
    for code, start_date in start_dates.items():
        set_account_start_date(conn, code, start_date)
    for code, color in colors.items():
        set_account_color(conn, code, color)
    return len(accounts)


def load_accounts_csv(accounts_csv: Path, db_path: Path) -> int:
    """Upsert the accounts from one accounts.csv."""
    with connect(db_path) as conn:
        n = import_accounts(conn, _read_csv(accounts_csv))
    print(f"Loaded {n} accounts from {accounts_csv}")
    return n


def load_transfer_markers_csv(markers_csv: Path | None, db_path: Path) -> int:
    """Replace the transfer markers from a transfer_markers.csv (one `marker` column). None
    leaves the table empty, i.e. the built-in default applies. Returns how many were loaded."""
    markers = [row["marker"] for row in _read_csv(markers_csv)] if markers_csv else []
    with connect(db_path) as conn:
        stored = replace_transfer_markers(conn, markers)
    if markers_csv:
        print(f"Loaded {len(stored)} transfer markers from {markers_csv}")
    return len(stored)


def _parse_target(raw: str | None, line_no: int) -> int | None:
    """categories.csv `budget_target` (euros, `.` or `,` decimal, spaces allowed) -> cents.
    Empty or missing -> None (older files have no such column)."""
    text = (raw or "").replace("\u00a0", "").replace(" ", "").replace(",", ".")
    if not text:
        return None
    try:
        cents = to_cents(float(text))
    except (ValueError, OverflowError):  # not a number, or inf (nan raises ValueError)
        cents = 0
    if cents <= 0:
        raise ValueError(
            f"categories.csv line {line_no}: budget_target must be a positive amount, got {raw!r}"
        )
    return cents


def import_categories(conn, rows: list[dict]) -> dict[str, int]:
    """Get-or-create each category along its full path; returns {path: id}. Assumes names
    don't contain the ` / ` separator (the export format's only constraint).

    The optional `budget_target` column (monthly euros) sets the category's target (a group's
    covers its subtree). A branch holds one target, so one below a targeted category is dropped
    with a note."""
    path_to_id: dict[str, int] = {}
    for line_no, row in enumerate(rows, start=2):
        path = row["path"]
        if not path:
            continue
        parent_id: int | None = None
        chain: list[str] = []
        for name in path.split(PATH_SEP):
            chain.append(name)
            key = PATH_SEP.join(chain)
            if key not in path_to_id:
                existing = conn.execute(
                    "SELECT id FROM categories WHERE name = ? AND parent_id IS ?", (name, parent_id)
                ).fetchone()
                path_to_id[key] = (
                    existing[0]
                    if existing
                    else conn.execute(
                        "INSERT INTO categories (name, parent_id) VALUES (?, ?)", (name, parent_id)
                    ).lastrowid
                )
            parent_id = path_to_id[key]
        target = _parse_target(row.get("budget_target"), line_no)
        if target is not None:
            conn.execute("UPDATE categories SET budget_target_cents = ? WHERE id = ?", (target, parent_id))
    # Sorted by path: a targeted ancestor comes before the targets below it.
    targeted: list[str] = []
    for path, cid in sorted(path_to_id.items()):
        if (
            conn.execute(
                "SELECT 1 FROM categories WHERE id = ? AND budget_target_cents IS NOT NULL", (cid,)
            ).fetchone()
            is None
        ):
            continue
        above = next((t for t in targeted if path.startswith(t + PATH_SEP)), None)
        if above is not None:
            print(f"Dropping budget target on {path!r}: {above!r} already has one (one target per branch)")
            conn.execute("UPDATE categories SET budget_target_cents = NULL WHERE id = ?", (cid,))
        else:
            targeted.append(path)
    return path_to_id


def import_rules(conn, rows: list[dict], path_to_id: dict[str, int]) -> int:
    """Insert each rule under the category named by its path; skip (with a note) unknown paths and
    unknown account codes (the optional `account` column, empty = all accounts)."""
    accounts = {code for (code,) in conn.execute("SELECT code FROM accounts")}
    count = 0
    for row in rows:
        category_id = path_to_id.get(row["category_path"])
        if category_id is None:
            print(f"Skipping rule for unknown category path: {row['category_path']!r}")
            continue
        account_id = (row.get("account") or "").strip() or None
        if account_id is not None and account_id not in accounts:
            print(f"Skipping rule {row['pattern']!r} for unknown account: {account_id!r}")
            continue
        conn.execute(
            "INSERT INTO label_rules (category_id, pattern, is_income_anchor, description, account_id) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                category_id,
                row["pattern"],
                1 if row["is_income_anchor"] == "1" else 0,
                row["description"] or None,
                account_id,
            ),
        )
        count += 1
    return count


def resolve_overrides(conn: sqlite3.Connection, rows: list[dict]) -> dict[str, int]:
    """Map each override row's import_hash to the transaction it applies to.

    By import_hash first. A hash not in the DB falls back to the row's identity columns (account,
    operation date, libellé, amounts): a row uploaded under the account code used to hash
    differently from the same row rebuilt from inputs/ under the filename alias. Identical
    operations are matched in order, never twice. Rows found neither way are left out; files
    older than the identity columns match by hash only."""
    ids: dict[str, int] = {}
    pending: list[dict] = []
    for row in rows:
        found = conn.execute(
            "SELECT id FROM transactions WHERE import_hash = ?", (row["import_hash"],)
        ).fetchone()
        if found:
            ids[row["import_hash"]] = found[0]
        else:
            pending.append(row)
    claimed = set(ids.values())
    for row in pending:
        if not (row.get("account_id") and row.get("date_operation") and row.get("debit_cents")):
            continue
        candidates = conn.execute(
            # trim: _read_csv strips the cells, the stored libellé keeps its trailing spaces
            "SELECT id FROM transactions WHERE account_id = ? AND date_operation = ? AND trim(libelle) = ? "
            "AND debit_cents = ? AND credit_cents = ? ORDER BY id",
            (
                row["account_id"],
                row["date_operation"],
                row["libelle"],
                int(row["debit_cents"]),
                int(row["credit_cents"] or 0),
            ),
        ).fetchall()
        free = next((id_ for (id_,) in candidates if id_ not in claimed), None)
        if free is not None:
            ids[row["import_hash"]] = free
            claimed.add(free)
    return ids


def import_overrides(
    conn, rows: list[dict], path_to_id: dict[str, int], ids_by_hash: dict[str, int]
) -> tuple[int, int]:
    """Re-apply manual category/kind overrides to the transactions resolve_overrides found.
    Returns (applied, skipped). A skipped row = a transaction not in this DB (statement not
    imported) or an override pointing at an unknown category path."""
    applied = skipped = 0
    for row in rows:
        id_ = ids_by_hash.get(row["import_hash"])
        if id_ is None:
            skipped += 1
            continue
        touched = False
        if row["category_path"]:
            category_id = path_to_id.get(row["category_path"])
            if category_id is None:
                print(f"Skipping category override for unknown path: {row['category_path']!r}")
            else:
                conn.execute(
                    "UPDATE transactions SET category_id = ?, category_manual = 1, rule_id = NULL WHERE id = ?",
                    (category_id, id_),
                )
                touched = True
                # The 2nd part only goes with a 1st category applied on this very row (a split row
                # always has one); optional columns, an unknown path or a bad amount skips it.
                split_id = path_to_id.get(row.get("split_category") or "")
                split_cents = int(row["split_cents"]) if row.get("split_cents") else 0
                total = conn.execute(
                    "SELECT MAX(debit_cents, credit_cents) FROM transactions WHERE id = ?", (id_,)
                ).fetchone()[0]
                if split_id is not None and split_id != category_id and 0 < split_cents < total:
                    conn.execute(
                        "INSERT OR REPLACE INTO transaction_splits (transaction_id, category_id, amount_cents) "
                        "VALUES (?, ?, ?)",
                        (id_, split_id, split_cents),
                    )
                elif row.get("split_category"):
                    print(f"Skipping split override on {row['import_hash']!r}: unknown path or bad amount")
        # note column is optional (older exports predate it); row.get tolerates its absence.
        if row.get("note"):
            conn.execute("UPDATE transactions SET note = ? WHERE id = ?", (row["note"], id_))
            touched = True
        if row["kind"]:
            # Drop any auto pairing the fresh import made; manual pairs are re-linked afterwards
            # by restore_manual_pairs from the transfer_pair column.
            conn.execute(
                "UPDATE transactions SET kind = ?, kind_manual = 1, transfer_group_id = NULL WHERE id = ?",
                (row["kind"], id_),
            )
            touched = True
        applied += touched
    return applied, skipped


def restore_manual_pairs(
    conn: sqlite3.Connection, rows: list[dict], ids_by_hash: dict[str, int]
) -> tuple[int, int]:
    """Re-link manual transfer pairs from the overrides' `transfer_pair` column (the partner leg's
    import_hash). Runs after import_overrides, which already made both legs manual transfers.
    Returns (restored, unmatched); an unmatched leg (partner not re-imported) stays a single-leg
    manual transfer, still out of the totals. Older files without the column restore no pairs."""
    pairs = {
        frozenset((row["import_hash"], row["transfer_pair"]))
        for row in rows
        if row.get("transfer_pair") and row["transfer_pair"] != row["import_hash"]
    }
    restored = unmatched = 0
    next_group = (
        conn.execute("SELECT COALESCE(MAX(transfer_group_id), 0) FROM transactions").fetchone()[0] + 1
    )
    for pair in pairs:
        ids = [
            ids_by_hash[hash_]
            for hash_ in pair
            if hash_ in ids_by_hash
            and conn.execute(
                "SELECT 1 FROM transactions WHERE id = ? AND kind_manual = 1 AND kind = 'transfer'",
                (ids_by_hash[hash_],),
            ).fetchone()
        ]
        if len(ids) != 2:
            unmatched += 1
            continue
        conn.execute("UPDATE transactions SET transfer_group_id = ? WHERE id IN (?, ?)", (next_group, *ids))
        next_group += 1
        restored += 1
    return restored, unmatched


def import_csv(
    categories_csv: Path, rules_csv: Path, db_path: Path, overrides_csv: Path | None = None
) -> None:
    """Replace the categories and rules, restore the manual overrides, then recompute periods,
    transfers and rule assignments over the transactions already in the DB."""
    categories = _read_csv(categories_csv)
    rules = _read_csv(rules_csv)
    overrides = _read_csv(overrides_csv) if overrides_csv else []

    with connect(db_path) as conn:
        conn.execute("DELETE FROM transaction_splits")  # the categories they point at go next
        conn.execute("UPDATE transactions SET category_id = NULL, category_manual = 0, rule_id = NULL")
        conn.execute("DELETE FROM label_rules")
        conn.execute("DELETE FROM categories")
        path_to_id = import_categories(conn, categories)
        n_rules = import_rules(conn, rules, path_to_id)
        # Manual overrides are applied before the recompute tail: apply_rules skips category_manual=1
        # rows and recompute_transfers leaves kind_manual=1 legs alone, so the overrides survive.
        ids_by_hash = resolve_overrides(conn, overrides)
        n_over, n_skip = import_overrides(conn, overrides, path_to_id, ids_by_hash)
        n_pairs, n_unpaired = restore_manual_pairs(conn, overrides, ids_by_hash)
        n_cat = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]

    n_transfer_legs = recompute_all(db_path)
    summary = f"Imported {n_cat} categories and {n_rules} rules into {db_path}"
    if overrides_csv:
        summary += f"; restored {n_over} overrides ({n_skip} skipped - transaction not found)"
        if n_pairs or n_unpaired:
            summary += f", {n_pairs} manual transfer pairs ({n_unpaired} with a missing leg)"
    print(summary + f"; {n_transfer_legs} transfer legs flagged")
