import hashlib
import os
import sqlite3
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from pathlib import Path

# The private data (the SQLite database, the config dir with accounts, taxonomy, bank_profiles.toml and
# settings.toml, and the bank-statement archive that reset_db.py rebuilds every transaction from) lives
# in one data folder outside the tracked files: `compta.db`, `config/`, `inputs/`, and `backups/`
# next to the database (core/config_export.py::backups_dir). There is no default folder.
DATA_DIR_VAR = "COMPTA_DATA_DIR"
# Each of these overrides one path of the data folder (the demo and the tests point them elsewhere).
DB_VAR = "COMPTA_DB"
CONFIG_DIR_VAR = "COMPTA_CONFIG_DIR"
INPUTS_DIR_VAR = "COMPTA_INPUTS_DIR"
NOT_CONFIGURED = (
    "Le dossier de données n'est pas configuré : choisissez-le dans l'application "
    f"ou définissez la variable d'environnement {DATA_DIR_VAR}."
)


@dataclass(frozen=True)
class DataPaths:
    db: Path
    config: Path
    inputs: Path


def pointer_file() -> Path:
    """Per-user file holding the data folder chosen in the UI (the DB lives inside that folder, so it
    cannot hold its own location)."""
    base = Path(os.environ["APPDATA"]) if "APPDATA" in os.environ else Path.home() / ".config"
    return base / "compta-maison" / "data_dir.txt"


def data_dir_from(env: Mapping[str, str]) -> Path | None:
    """The configured data folder: COMPTA_DATA_DIR, else the one chosen in the UI, else None."""
    if DATA_DIR_VAR in env:
        return Path(env[DATA_DIR_VAR])
    pointer = pointer_file()
    text = pointer.read_text(encoding="utf-8").strip() if pointer.is_file() else ""
    return Path(text) if text else None


def paths_in(data_dir: Path, env: Mapping[str, str]) -> DataPaths:
    """The three private paths: each override variable if set, else its place in `data_dir`."""

    def pick(var: str, name: str) -> Path:
        return Path(env[var]) if var in env else data_dir / name

    return DataPaths(
        pick(DB_VAR, "compta.db"), pick(CONFIG_DIR_VAR, "config"), pick(INPUTS_DIR_VAR, "inputs")
    )


def locate_paths(env: Mapping[str, str] | None = None) -> tuple[DataPaths | None, str | None]:
    """(paths, None) when configured, (None, None) when not, (None, French reason) when a data folder
    is configured but missing (an unplugged drive, a typo)."""
    env = os.environ if env is None else env
    overridden = all(var in env for var in (DB_VAR, CONFIG_DIR_VAR, INPUTS_DIR_VAR))
    data_dir = data_dir_from(env)
    if overridden:
        return paths_in(data_dir or Path(), env), None  # no path is taken from the data folder
    if data_dir is None:
        return None, None
    if not data_dir.is_dir():
        return None, f"Le dossier de données {data_dir} n'existe pas."
    return paths_in(data_dir, env), None


def set_data_dir(text: str) -> Path:
    """Create the folder if needed and remember it as the data folder (French ValueError when unusable)."""
    path = Path(text.strip().strip('"'))
    if not path.is_absolute():
        raise ValueError("Le chemin doit être absolu (par exemple D:\\compta-data).")
    if path.exists() and not path.is_dir():
        raise ValueError(f"{path} n'est pas un dossier.")
    pointer = pointer_file()
    try:
        path.mkdir(parents=True, exist_ok=True)
        pointer.parent.mkdir(parents=True, exist_ok=True)
        pointer.write_text(str(path), encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"Impossible d'utiliser ce dossier : {exc.strerror}.") from exc
    return path


# Accounts are user data, not code: they are loaded from an `accounts.csv` (see
# scripts/import_csv.py::import_accounts) by reset_db.py - from the private config dir, a
# `backups/<ts>/` snapshot, or the fictional example in `data/`. init_db seeds none.

SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    code                 TEXT PRIMARY KEY,
    label                TEXT NOT NULL,
    type                 TEXT NOT NULL,                 /* 'checking' | 'savings' */
    sort_order           INTEGER NOT NULL DEFAULT 0,
    deposit_pattern      TEXT,                          /* external savings: libellé substring (case-insensitive) identifying its deposits */
    start_date           TEXT,                          /* ISO date: rows of this account valued earlier are not imported; NULL = none */
    color                TEXT                           /* ACCOUNT_COLORS name; NULL = a default picked by position (frontend) */
);

CREATE TABLE IF NOT EXISTS account_aliases (
    alias TEXT PRIMARY KEY,
    code  TEXT NOT NULL REFERENCES accounts(code) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS categories (
    id        INTEGER PRIMARY KEY,
    name      TEXT NOT NULL,
    parent_id INTEGER REFERENCES categories(id),
    budget_target_cents INTEGER,               /* monthly spending cap (one per branch); NULL = none */
    UNIQUE (parent_id, name)
);
/* NULLs are distinct in a UNIQUE constraint: top-level names need an index of their own */
CREATE UNIQUE INDEX IF NOT EXISTS idx_categories_top_level_name ON categories(name) WHERE parent_id IS NULL;

CREATE TABLE IF NOT EXISTS label_rules (
    id               INTEGER PRIMARY KEY,
    category_id      INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE,
    pattern          TEXT NOT NULL,
    is_income_anchor INTEGER NOT NULL DEFAULT 0,
    description      TEXT,
    account_id       TEXT REFERENCES accounts(code)      /* NULL = all accounts; a rule of an account beats a global one */
);

/* Label prefixes identifying a virement for transfer auto-pairing (core/transfers.py).
   Empty = the built-in default (DEFAULT_TRANSFER_MARKERS); '*' = any label. */
CREATE TABLE IF NOT EXISTS transfer_markers (
    marker TEXT PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS transactions (
    id                INTEGER PRIMARY KEY,
    date_operation    TEXT NOT NULL,
    date_valeur       TEXT NOT NULL,
    budget_month      TEXT NOT NULL,
    libelle           TEXT NOT NULL,
    debit_cents       INTEGER NOT NULL DEFAULT 0,
    credit_cents      INTEGER NOT NULL DEFAULT 0,
    account           TEXT NOT NULL,                          /* raw string; feeds import_hash */
    account_id        TEXT REFERENCES accounts(code),         /* canonical, for display/grouping */
    kind              TEXT NOT NULL DEFAULT 'expense',        /* 'income' | 'expense' | 'transfer' */
    kind_manual       INTEGER NOT NULL DEFAULT 0,
    /* kind='transfer' is excluded from income/expense/category totals (see real_flow_clause).
       Paired internal transfers also share a transfer_group_id; single-legged external-savings
       deposits are kind='transfer' with transfer_group_id IS NULL (that's the "internal pair" flag). */
    transfer_group_id INTEGER,
    category_id       INTEGER REFERENCES categories(id) ON DELETE SET NULL,
    category_manual   INTEGER NOT NULL DEFAULT 0,
    note              TEXT,                                   /* free-text user annotation for a manual assignment */
    rule_id           INTEGER,
    import_hash       TEXT UNIQUE NOT NULL
);

/* The 2nd part of an operation split across two categories; part 1 is the row itself minus this
   amount. A split row always has a non-null category_id and a real-flow kind (core/transfers.py
   drops the split of a row that becomes a transfer). */
CREATE TABLE IF NOT EXISTS transaction_splits (
    transaction_id INTEGER PRIMARY KEY REFERENCES transactions(id) ON DELETE CASCADE,
    category_id    INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE,
    amount_cents   INTEGER NOT NULL                          /* > 0 and < the operation's amount */
);

/* One row per category part of every operation (two for a split one, else one): what the
   per-category aggregates read. The split amount comes off the debit or the credit, whichever
   the operation carries. */
CREATE VIEW IF NOT EXISTS transaction_parts AS
SELECT t.id AS transaction_id, 1 AS part, t.category_id, t.budget_month, t.kind,
       t.debit_cents - CASE WHEN t.debit_cents > 0 THEN COALESCE(s.amount_cents, 0) ELSE 0 END AS debit_cents,
       t.credit_cents - CASE WHEN t.debit_cents > 0 THEN 0 ELSE COALESCE(s.amount_cents, 0) END AS credit_cents
FROM transactions t LEFT JOIN transaction_splits s ON s.transaction_id = t.id
UNION ALL
SELECT s.transaction_id, 2, s.category_id, t.budget_month, t.kind,
       CASE WHEN t.debit_cents > 0 THEN s.amount_cents ELSE 0 END,
       CASE WHEN t.debit_cents > 0 THEN 0 ELSE s.amount_cents END
FROM transaction_splits s JOIN transactions t ON t.id = s.transaction_id;

CREATE INDEX IF NOT EXISTS idx_transactions_budget_month ON transactions(budget_month);
CREATE INDEX IF NOT EXISTS idx_transactions_category ON transactions(category_id);
CREATE INDEX IF NOT EXISTS idx_transactions_account ON transactions(account_id);
CREATE INDEX IF NOT EXISTS idx_transactions_account_date ON transactions(account_id, date_operation);
CREATE INDEX IF NOT EXISTS idx_transactions_transfer ON transactions(transfer_group_id);
"""


def euros(cents: int) -> float:
    return cents / 100.0


def to_cents(amount: float) -> int:
    return int(round(amount * 100))


def real_flow_clause(col: str = "kind") -> str:
    """SQL predicate selecting only real flows (income/expense) - i.e. excluding ALL transfers:
    both paired internal transfers and single-legged external-savings deposits, which share
    kind='transfer'. Use transfer_group_id IS NOT NULL to single out *paired* internal pairs."""
    return f"{col} IN ('income', 'expense')"


def savings_accounts(conn: sqlite3.Connection) -> list[tuple[str, str, str | None]]:
    """(code, label, deposit_pattern) for every type='savings' account, ordered for display.
    deposit_pattern is non-null only for external accounts (no imported statement; their
    deposits are checking-account rows whose libellé contains the pattern)."""
    return conn.execute(
        "SELECT code, label, deposit_pattern FROM accounts WHERE type = 'savings' ORDER BY sort_order, code"
    ).fetchall()


def deposit_match_clause(alias: str = "") -> str:
    """SQL predicate (one `?` = the deposit_pattern) for the rows funding an external savings
    account: a checking-account row whose libellé contains the pattern, any case. The one definition
    shared by recompute_transfers (marks them), the savings net (sums them) and the drill-down."""
    p = f"{alias}." if alias else ""
    return (
        f"(instr(casefold({p}libelle), casefold(?)) > 0 "
        f"AND {p}account_id IN (SELECT code FROM accounts WHERE type = 'checking'))"
    )


def checking_codes(conn: sqlite3.Connection) -> set[str]:
    """Codes of the checking accounts (the python twin of deposit_match_clause's account test)."""
    return {code for (code,) in conn.execute("SELECT code FROM accounts WHERE type = 'checking'")}


def upsert_accounts(
    conn: sqlite3.Connection,
    accounts: list[tuple[str, str, str, int, str | None]],
    aliases: list[tuple[str, str]],
) -> None:
    """Insert or update canonical accounts and their import aliases.

    accounts: (code, label, type, sort_order, deposit_pattern).
    deposit_pattern is set only for *external* savings accounts that have no imported statement
    (e.g. a child's Livret A): their deposits are detected by this libellé substring on a
    checking account rather than by rows of their own. None for imported accounts.
    aliases: (alias, code) - import strings (from filenames or manual entry) mapped to a code.
    Upserts rather than replaces so transactions already pointing at an account stay valid."""
    conn.executemany(
        "INSERT INTO accounts (code, label, type, sort_order, deposit_pattern) "
        "VALUES (?, ?, ?, ?, ?) ON CONFLICT(code) DO UPDATE SET label = excluded.label, "
        "type = excluded.type, sort_order = excluded.sort_order, deposit_pattern = excluded.deposit_pattern",
        accounts,
    )
    conn.executemany(
        "INSERT INTO account_aliases (alias, code) VALUES (?, ?) "
        "ON CONFLICT(alias) DO UPDATE SET code = excluded.code",
        [(alias.strip().upper(), code) for alias, code in aliases],
    )


def set_account_start_date(conn: sqlite3.Connection, code: str, start_date: date | None) -> None:
    """Set (or clear) the account's own cutoff; upsert_accounts leaves it alone."""
    conn.execute(
        "UPDATE accounts SET start_date = ? WHERE code = ?",
        (start_date.isoformat() if start_date else None, code),
    )


def set_account_color(conn: sqlite3.Connection, code: str, color: str | None) -> None:
    """Set (or clear) the account's colour; upsert_accounts leaves it alone."""
    conn.execute("UPDATE accounts SET color = ? WHERE code = ?", (color, code))


def rename_account(conn: sqlite3.Connection, old: str, new: str) -> None:
    """Give account `old` the code `new` (not an account yet): its aliases, rules and operations follow.
    `transactions.account`, the raw import string hashed into import_hash, is left as it is. The
    caller re-saves the aliases, the former code included."""
    conn.execute(
        "INSERT INTO accounts (code, label, type, sort_order, deposit_pattern, start_date, color) "
        "SELECT ?, label, type, sort_order, deposit_pattern, start_date, color FROM accounts WHERE code = ?",
        (new, old),
    )
    for table, column in (
        ("account_aliases", "code"),
        ("label_rules", "account_id"),
        ("transactions", "account_id"),
    ):
        conn.execute(f"UPDATE {table} SET {column} = ? WHERE {column} = ?", (new, old))
    conn.execute("DELETE FROM accounts WHERE code = ?", (old,))


def account_start_dates(conn: sqlite3.Connection) -> dict[str, date]:
    """code -> the account's own cutoff, for the accounts that have one."""
    return {
        code: date.fromisoformat(start)
        for code, start in conn.execute("SELECT code, start_date FROM accounts WHERE start_date IS NOT NULL")
    }


ACCOUNT_TYPES = ("checking", "savings")
# The palette an account colour is picked from (names only; frontend/src/lib/accountColors.ts maps
# them to classes and keeps the same order, which sets the default colour by position).
ACCOUNT_COLORS = ("blue", "orange", "violet", "teal", "pink", "amber", "lime", "slate")


def account_aliases_by_code(conn: sqlite3.Connection) -> dict[str, list[str]]:
    """code -> its aliases besides the code itself (always an alias), alphabetical."""
    by_code: dict[str, list[str]] = {}
    for alias, code in conn.execute("SELECT alias, code FROM account_aliases ORDER BY alias"):
        if alias != code:
            by_code.setdefault(code, []).append(alias)
    return by_code


def claim_names(owner: dict[str, str], code: str, names: list[str]) -> tuple[str, str] | None:
    """Record `names` (uppercased, blanks dropped) as account `code`'s in `owner` (name -> code). Returns
    (name, other_code) for the first one another account already has: a name designates one account."""
    for name in dict.fromkeys(n.strip().upper() for n in names if n.strip()):
        if owner.setdefault(name, code) != code:
            return name, owner[name]
    return None


def get_transfer_markers(conn: sqlite3.Connection) -> list[str]:
    """The configured transfer markers, in the order they were saved (may be empty)."""
    return [m for (m,) in conn.execute("SELECT marker FROM transfer_markers ORDER BY rowid")]


def replace_transfer_markers(conn: sqlite3.Connection, markers: list[str]) -> list[str]:
    """Replace the transfer markers (blanks dropped, duplicates removed keeping the first).
    An empty list means "use the built-in default". Returns the stored list."""
    cleaned = list(dict.fromkeys(m.strip() for m in markers if m.strip()))
    conn.execute("DELETE FROM transfer_markers")
    conn.executemany("INSERT INTO transfer_markers (marker) VALUES (?)", [(m,) for m in cleaned])
    return cleaned


def account_names(conn: sqlite3.Connection) -> list[tuple[str, str]]:
    """(name, code), uppercased, for every name an account goes by: its code (an identifier, always
    an alias), its label (the name shown, one name among others) and its other aliases (a filename's
    account part, a former bank name). Filenames resolve on all of them (load_account_aliases),
    transfer labels on all but the code (core/transfers.py::account_refs)."""
    rows = conn.execute("SELECT alias, code FROM account_aliases").fetchall()
    rows += conn.execute("SELECT label, code FROM accounts").fetchall()
    return [(name.strip().upper(), code) for name, code in rows if name.strip()]


def load_account_aliases(conn: sqlite3.Connection) -> dict[str, str]:
    """name (uppercased: code, label or alias) -> canonical account code."""
    return dict(account_names(conn))


def resolve_account_code(raw: str, aliases: dict[str, str]) -> str | None:
    """Map a raw import account string to a canonical code: exact alias match first,
    then the longest alias contained in the string. None if nothing matches."""
    key = raw.strip().upper()
    if key in aliases:
        return aliases[key]
    contained = [(alias, code) for alias, code in aliases.items() if alias in key]
    if contained:
        return max(contained, key=lambda pair: len(pair[0]))[1]
    return None


def _row_hash(
    account: str, date_op: str, libelle: str, debit: float, credit: float, occurrence: int = 0
) -> str:
    """Identity of one operation. Amounts are hashed as euro floats (not cents) and
    `occurrence` stays out of the key when 0 so hashes of rows imported by earlier
    versions remain valid. Never change this formula for occurrence 0.
    `occurrence` distinguishes genuinely identical rows within one statement."""
    key = f"{account}|{date_op}|{libelle}|{debit}|{credit}"
    if occurrence:
        key += f"|{occurrence}"
    return hashlib.sha256(key.encode()).hexdigest()


@contextmanager
def connect(db_path: Path) -> Iterator[sqlite3.Connection]:
    """Connection with foreign keys on; commits on success, rolls back on error, always closes."""
    # Routes run in a thread pool: wait up to 30 s (not the default 5) for another request's write.
    conn = sqlite3.connect(db_path, timeout=30)
    conn.execute("PRAGMA foreign_keys = ON")
    # SQLite's lower() folds ASCII only; this lets SQL fold case exactly like Python does
    # (deposit_pattern matching, core/transfers.py::_is_external_deposit).
    conn.create_function("casefold", 1, lambda s: s.casefold() if s is not None else None, deterministic=True)
    try:
        with conn:
            yield conn
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Schema initialisation
# ---------------------------------------------------------------------------


def init_db(db_path: Path) -> None:
    """Create the schema if absent. Idempotent. Seeds no accounts (they're user data - see
    upsert_accounts; reset_db.py loads them from accounts.csv).

    Early-dev: there is no migration ladder - the schema is a single version. If the
    shape changes, rebuild with scripts/reset_db.py (snapshots taxonomy+overrides first).
    """
    with connect(db_path) as conn:
        conn.executescript(SCHEMA)


# ---------------------------------------------------------------------------
# Imports and assignments
# ---------------------------------------------------------------------------


def import_transactions(rows: list[dict], db_path: Path) -> int:
    """Insert rows into the transactions table, skipping duplicates.

    Each row must carry the keys produced by core.parsing.parse_csv plus 'account'.
    Returns the number of newly inserted rows.

    A row is a duplicate when its import_hash exists, or when the resolved account already holds
    as many identical operations (same date, libellé, amounts) as this one's occurrence - so the
    same statement imported under two raw account strings that map to one account (e.g. inferred
    'JOINT' from the filename, then typed 'Compte joint') isn't imported twice.
    """
    inserted = 0
    occurrences: dict[tuple, int] = {}
    with connect(db_path) as conn:
        aliases = load_account_aliases(conn)
        for row in rows:
            date_op = str(row["Date operation"])[:10]
            date_val = str(row["Date valeur"])[:10]
            libelle = str(row["Libelle"])
            debit, credit = float(row["Debit"]), float(row["Credit"])
            account = str(row["account"])
            identity = (account, date_op, libelle, debit, credit)
            occurrence = occurrences.get(identity, 0)
            occurrences[identity] = occurrence + 1
            h = _row_hash(*identity, occurrence)
            kind = "income" if credit > 0 else "expense"
            account_id = resolve_account_code(account, aliases)
            debit_cents, credit_cents = to_cents(debit), to_cents(credit)
            if account_id is not None:
                # Counts rows inserted earlier in this same call too, which is what keeps two
                # genuinely identical operations of one file (occurrence 0 and 1) both importable.
                existing = conn.execute(
                    "SELECT COUNT(*) FROM transactions WHERE account_id = ? AND date_operation = ? "
                    "AND libelle = ? AND debit_cents = ? AND credit_cents = ?",
                    (account_id, date_op, libelle, debit_cents, credit_cents),
                ).fetchone()[0]
                if existing > occurrence:
                    continue  # already imported (possibly under another alias of the account)
            try:
                conn.execute(
                    "INSERT INTO transactions "
                    "(date_operation, date_valeur, budget_month, libelle, debit_cents, credit_cents, "
                    "account, account_id, kind, import_hash) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        date_op,
                        date_val,
                        date_val[:7],  # calendar month; core.periods reassigns paycheck periods
                        libelle,
                        debit_cents,
                        credit_cents,
                        account,
                        account_id,
                        kind,
                        h,
                    ),
                )
                inserted += 1
            except sqlite3.IntegrityError:
                pass  # duplicate - skip
    return inserted
