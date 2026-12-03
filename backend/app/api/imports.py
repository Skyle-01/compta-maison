from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Form, HTTPException, UploadFile

from app.api.deps import ConfigDir, DbPath, InputsDir
from app.core.bank_profiles import PROFILES_FILENAME, BankProfile, BankProfileError, load_bank_profiles
from app.core.categorize import uncategorized_balance
from app.core.inputs import (
    account_coverage,
    archive_statement,
    effective_start,
    gap_warning,
    import_inputs_dir,
    last_value_date,
    start_warning,
)
from app.core.parsing import CsvValidationError, infer_account, parse_statement, rows_since
from app.core.recompute import recompute_all
from app.core.settings import SETTINGS_FILENAME, SettingsError, load_start_date
from app.db import (
    account_start_dates,
    connect,
    import_transactions,
    load_account_aliases,
    resolve_account_code,
)
from app.schemas import AccountCoverage, ImportResult, InputFileResult, InputsImportResult

router = APIRouter(prefix="/api/imports", tags=["imports"])


def config_profiles(config_dir: Path) -> list[BankProfile]:
    try:
        return load_bank_profiles(config_dir)
    except BankProfileError as exc:
        raise HTTPException(500, detail=[f"{PROFILES_FILENAME} invalide : {exc}"]) from exc


def config_start_date(config_dir: Path) -> date | None:
    try:
        return load_start_date(config_dir)
    except SettingsError as exc:
        raise HTTPException(500, detail=[f"{SETTINGS_FILENAME} invalide : {exc}"]) from exc


@router.post("", status_code=201)
def upload_csv(
    file: UploadFile,
    db_path: DbPath,
    config_dir: ConfigDir,
    inputs_dir: InputsDir,
    account: Annotated[str, Form()] = "",
) -> ImportResult:
    profiles = config_profiles(config_dir)
    start_date = config_start_date(config_dir)
    with connect(db_path) as conn:
        aliases = load_account_aliases(conn)
        known_codes = [code for (code,) in conn.execute("SELECT code FROM accounts ORDER BY sort_order")]

    # The account string feeds import_hash. reset_db.py hashes the string inferred from the
    # filename, so prefer it whenever it names the same account as the one picked (the Import page
    # sends the code): manual overrides then reattach to the rebuilt rows.
    inferred = infer_account(file.filename or "", profiles)
    account = account.strip()
    inferred_code = resolve_account_code(inferred, aliases) if inferred else None
    if not account or (inferred_code is not None and inferred_code == resolve_account_code(account, aliases)):
        account = inferred or ""
    if not account:
        raise HTTPException(422, detail=["Aucun compte choisi, et le nom du fichier n’en désigne aucun"])
    code = resolve_account_code(account, aliases)
    if code is None:
        raise HTTPException(
            422,
            detail=[f"« {account} » ne désigne aucun compte connu ({', '.join(known_codes)})"],
        )

    content = file.file.read()
    try:
        profile, rows = parse_statement(content, profiles)
    except CsvValidationError as exc:
        raise HTTPException(422, detail=exc.errors) from exc
    with connect(db_path) as conn:
        own_start = account_start_dates(conn).get(code)
    rows, rows_before_start = rows_since(rows, effective_start(start_date, own_start))
    for row in rows:
        row["account"] = account
    archived_as = archive_statement(inputs_dir, file.filename or "", content, account, profiles)

    last = last_value_date(db_path, code)  # before the insert
    gap = gap_warning(last, rows)
    late_start = start_warning(db_path, last, rows)
    rows_new = import_transactions(rows, db_path)
    recompute_all(db_path)

    # Budget months the file spans (its account over its value dates), read back after the
    # paycheck-period recompute; also right when every row was a duplicate. Empty when every row
    # predates the start date.
    months: list[str] = []
    if rows:
        with connect(db_path) as conn:
            months = [
                m
                for (m,) in conn.execute(
                    "SELECT DISTINCT budget_month FROM transactions "
                    "WHERE account_id = ? AND date_valeur BETWEEN ? AND ? ORDER BY budget_month",
                    (code, rows[0]["Date valeur"], rows[-1]["Date valeur"]),
                )
            ]
    warnings: dict[str, float] = {}
    uncategorized_count = 0
    for month in months:
        stats = uncategorized_balance(db_path, month)
        uncategorized_count += stats["count"]
        if not stats["balanced"]:
            warnings[month] = stats["difference"]

    return ImportResult(
        account=account,
        rows_total=len(rows),
        rows_new=rows_new,
        rows_before_start=rows_before_start,
        uncategorized_count=uncategorized_count,
        balance_warnings=warnings,
        profile=profile.name,
        archived_as=archived_as,
        gap_warning=gap,
        start_warning=late_start,
    )


@router.get("/coverage")
def coverage(db_path: DbPath, config_dir: ConfigDir, inputs_dir: InputsDir) -> list[AccountCoverage]:
    """Per account, the dates the DB and the inputs/ statements cover, and the holes between them."""
    results = account_coverage(
        db_path, inputs_dir, config_profiles(config_dir), config_start_date(config_dir)
    )
    return [AccountCoverage(**asdict(r)) for r in results]


@router.post("/inputs")
def import_inputs(db_path: DbPath, config_dir: ConfigDir, inputs_dir: InputsDir) -> InputsImportResult:
    """Import every statement dropped in inputs/ into the existing DB (already imported rows are
    skipped), then recompute like an upload."""
    results = import_inputs_dir(
        db_path, inputs_dir, config_profiles(config_dir), config_start_date(config_dir)
    )
    recompute_all(db_path)
    return InputsImportResult(
        files=[InputFileResult(**asdict(r)) for r in results],
        rows_new=sum(r.rows_new for r in results),
    )
