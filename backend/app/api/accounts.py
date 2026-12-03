import sqlite3

from fastapi import APIRouter, HTTPException

from app.api.deps import ConfigDir, DbPath, InputsDir
from app.api.imports import config_profiles, config_start_date
from app.core.inputs import import_inputs_dir
from app.core.recompute import recompute_all
from app.db import (
    ACCOUNT_COLORS,
    ACCOUNT_TYPES,
    account_aliases_by_code,
    account_names,
    claim_names,
    connect,
    rename_account,
    set_account_color,
    set_account_start_date,
    upsert_accounts,
)
from app.schemas import Account, AccountIn, AccountSaved

router = APIRouter(prefix="/api/accounts", tags=["accounts"])


def _accounts(conn: sqlite3.Connection) -> list[Account]:
    aliases = account_aliases_by_code(conn)
    rows = conn.execute(
        "SELECT code, label, type, sort_order, deposit_pattern, start_date, color FROM accounts "
        "ORDER BY sort_order, code"
    ).fetchall()
    return [
        Account(
            code=code,
            label=label,
            type=type_,
            sort_order=sort_order,
            deposit_pattern=pattern,
            aliases=aliases.get(code, []),
            start_date=start,
            color=color,
        )
        for code, label, type_, sort_order, pattern, start, color in rows
    ]


@router.get("")
def list_accounts(db_path: DbPath) -> list[Account]:
    with connect(db_path) as conn:
        return _accounts(conn)


@router.put("/{code}")
def save_account(
    code: str, body: AccountIn, db_path: DbPath, config_dir: ConfigDir, inputs_dir: InputsDir
) -> AccountSaved:
    """Create the account, or update its label, aliases, deposit pattern, start date and colour (its
    type never changes). A new `code` in the body renames an existing account, its former code becoming
    one of its aliases. A new name may designate a statement of inputs/ that was skipped so far: rescan
    them (already imported rows are skipped). Aliases and the deposit pattern decide which operations
    are transfers: re-derive them. A moved start date only applies to later imports (rows already in stay)."""
    old = code.strip().upper()
    code = (body.code or old).strip().upper()
    renamed = code != old
    label = body.label.strip()
    pattern = (body.deposit_pattern or "").strip() or None
    if not code or not label:
        raise HTTPException(status_code=422, detail="Le code et le libellé du compte sont obligatoires")
    if body.type not in ACCOUNT_TYPES:
        raise HTTPException(status_code=422, detail="Type : « checking » ou « savings » attendu")
    if pattern and body.type != "savings":
        raise HTTPException(
            status_code=422, detail="Le motif de dépôt est réservé aux comptes d'épargne externes"
        )
    if body.color is not None and body.color not in ACCOUNT_COLORS:
        raise HTTPException(status_code=422, detail=f"Couleur : une de {', '.join(ACCOUNT_COLORS)} attendue")
    aliases = [a for a in body.aliases if a.strip()]
    # Read before any write, so a broken config file fails the request with nothing changed.
    profiles, start_date = config_profiles(config_dir), config_start_date(config_dir)

    with connect(db_path) as conn:
        existing = conn.execute("SELECT type, sort_order FROM accounts WHERE code = ?", (old,)).fetchone()
        if renamed:
            if not existing:
                raise HTTPException(status_code=404, detail=f"Compte {old} introuvable")
            if conn.execute("SELECT 1 FROM accounts WHERE code = ?", (code,)).fetchone():
                raise HTTPException(
                    status_code=422, detail=f"Le code {code} est déjà celui d'un autre compte"
                )
            aliases.append(old)
        if existing and existing[0] != body.type:
            raise HTTPException(
                status_code=422, detail="Le type d'un compte ne peut pas changer après sa création"
            )
        owner = {name: other for name, other in account_names(conn) if other != old}
        clash = claim_names(owner, code, [code, label, *aliases])
        if clash:
            raise HTTPException(status_code=422, detail=f"« {clash[0]} » désigne déjà le compte {clash[1]}")
        if renamed:
            rename_account(conn, old, code)
        if existing:
            sort_order = existing[1]
        else:
            sort_order = conn.execute("SELECT COALESCE(MAX(sort_order), 0) + 1 FROM accounts").fetchone()[0]
        # The code is always one of its own aliases; the label is not stored as one.
        names = dict.fromkeys(
            [code, *(a.strip().upper() for a in aliases if a.strip().upper() != label.upper())]
        )
        conn.execute("DELETE FROM account_aliases WHERE code = ?", (code,))
        upsert_accounts(
            conn, [(code, label, body.type, sort_order, pattern)], [(name, code) for name in names]
        )
        set_account_start_date(conn, code, body.start_date)
        set_account_color(conn, code, body.color)
    rows_new = sum(result.rows_new for result in import_inputs_dir(db_path, inputs_dir, profiles, start_date))
    recompute_all(db_path)
    with connect(db_path) as conn:
        account = next(account for account in _accounts(conn) if account.code == code)
    return AccountSaved(**account.model_dump(), rows_new=rows_new)
