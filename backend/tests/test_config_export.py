"""POST /api/config/export: the Réglages « Enregistrer la configuration » button."""

import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient

from app.api.categories import _load_all
from app.core import config_export
from app.core.config_export import (
    CONFIG_FILES,
    account_rows,
    category_paths,
    category_rows,
    export_config,
    override_rows,
    rule_rows,
)
from app.db import connect, get_transfer_markers
from app.main import create_app
from scripts.import_csv import import_csv
from tests.api_helpers import _category_id, _export, _upload, _upload_transfers
from tests.conftest import isolate_reset_db, make_db

PRESERVED = {
    "bank_profiles.toml": b'[profiles.ma_banque]\ndelimiter = ","\n',
    "settings.toml": b"start_date = 2026-03-25\n",
    "notes.txt": "à garder\n".encode(),
}


def config(tmp_path):
    return tmp_path / "config"


def _write_preserved(tmp_path) -> None:
    config(tmp_path).mkdir(exist_ok=True)
    for name, content in PRESERVED.items():
        (config(tmp_path) / name).write_bytes(content)


def _state(db_path) -> dict:
    """Everything the config files carry, comparable across two DBs (ids differ)."""
    with connect(db_path) as conn:
        paths = category_paths(conn)
        return {
            "accounts": account_rows(conn),
            "categories": category_rows(conn),
            "rules": rule_rows(conn, paths),
            "overrides": sorted(override_rows(conn, paths)),
            "markers": get_transfer_markers(conn),
        }


def test_tests_never_write_the_real_config_dir(client, tmp_path):
    assert client.app.state.config_dir == config(tmp_path)


def test_writes_the_config_files(seeded_db, client, tmp_path):
    _upload(client)
    mystery = client.get("/api/transactions", params={"uncategorized": True}).json()["items"][0]
    client.patch(
        f"/api/transactions/{mystery['id']}",
        json={"category_id": _category_id(client, "courses"), "note": "à vérifier"},
    )
    client.put("/api/transfer-markers", json={"markers": ["VIR"]})

    resp = client.post("/api/config/export")

    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["config_dir"] == str(config(tmp_path))
    assert {k: body[k] for k in ("accounts", "categories", "rules", "overrides", "transfer_markers")} == {
        "accounts": 5,
        "categories": 6,
        "rules": 4,
        "overrides": 1,
        "transfer_markers": 1,
    }

    def read(name: str) -> list[str]:
        return (config(tmp_path) / name).read_text(encoding="utf-8-sig").splitlines()

    assert read("accounts.csv")[0] == "code;label;type;sort_order;deposit_pattern;aliases;start_date;color"
    assert "ENFANT;Livret enfant;savings;5;VERS LIVRET ENFANT;;;" in read("accounts.csv")
    assert "variable / sortie / bar;" in read("categories.csv")
    assert "fixe / salaire;EMPLOYEUR;1;;" in read("rules.csv")
    assert any(
        ";variable / courses;;MYSTERY SHOP;à vérifier;;JOINT;" in line for line in read("overrides.csv")
    )
    assert read("transfer_markers.csv") == ["marker", "VIR"]
    assert not list(config(tmp_path).glob("*.tmp"))


def test_leaves_other_config_files_alone(seeded_db, client, tmp_path):
    _write_preserved(tmp_path)

    assert client.post("/api/config/export").status_code == 200

    for name, content in PRESERVED.items():
        assert (config(tmp_path) / name).read_bytes() == content
    assert sorted(p.name for p in config(tmp_path).iterdir()) == sorted([*PRESERVED, *CONFIG_FILES])


def test_backs_up_the_previous_config_and_the_db(seeded_db, client, tmp_path):
    _upload(client)
    _write_preserved(tmp_path)
    export_config(seeded_db, config(tmp_path))
    client.post("/api/rules", json={"category_id": _category_id(client, "bar"), "pattern": "PUB"})
    previous = {name: (config(tmp_path) / name).read_bytes() for name in CONFIG_FILES}

    body = client.post("/api/config/export").json()

    backup = Path(body["backup_dir"])
    assert backup.parent == tmp_path / "backups"  # next to the DB
    assert {name: (backup / name).read_bytes() for name in CONFIG_FILES} == previous
    assert not (backup / "bank_profiles.toml").exists()  # only the files the save replaces
    with sqlite3.connect(backup / "compta.db") as copy:
        assert copy.execute("SELECT COUNT(*) FROM transactions").fetchone() == (4,)
    assert (config(tmp_path) / "rules.csv").read_bytes() != previous["rules.csv"]  # now has PUB


def test_first_save_backs_up_only_the_db_and_is_no_restore_source(seeded_db, client, tmp_path, monkeypatch):
    reset_db = isolate_reset_db(tmp_path, monkeypatch)
    older = tmp_path / "backups" / "20000101_000000"
    export_config(seeded_db, older)

    body = client.post("/api/config/export").json()

    backup = Path(body["backup_dir"])
    assert backup != older
    assert [p.name for p in backup.iterdir()] == ["compta.db"]
    assert reset_db._latest_backup(tmp_path / "backups") == older  # the DB-only backup is skipped


def test_a_save_backup_holds_the_older_config_and_is_no_restore_source(
    seeded_db, client, tmp_path, monkeypatch
):
    # The second save backs up the config of the first one (plus the DB); config/ then holds the
    # newer one, so restoring "the latest backup" would silently drop the edits made in between.
    reset_db = isolate_reset_db(tmp_path, monkeypatch)
    older = tmp_path / "backups" / "20000101_000000"
    export_config(seeded_db, older)
    export_config(seeded_db, config(tmp_path))

    backup = Path(client.post("/api/config/export").json()["backup_dir"])

    assert (backup / "categories.csv").exists() and (backup / "compta.db").exists()
    assert reset_db._latest_backup(tmp_path / "backups") == older


def test_an_interrupted_save_leaves_no_truncated_csv(seeded_db, client, tmp_path, monkeypatch):
    config(tmp_path).mkdir()
    for name in CONFIG_FILES:
        (config(tmp_path) / name).write_text("ancien\n", encoding="utf-8")
    real_replace = config_export.os.replace
    calls = []

    def flaky_replace(src, dst):
        calls.append(dst)
        if len(calls) == 2:
            raise PermissionError(13, "Permission refusée", str(src), None, str(dst))
        real_replace(src, dst)

    monkeypatch.setattr(config_export.os, "replace", flaky_replace)

    resp = client.post("/api/config/export")

    assert resp.status_code == 500
    assert resp.json()["detail"] == [
        f"Impossible d’écrire {config(tmp_path) / 'categories.csv'} : Permission refusée"
    ]
    assert not list(config(tmp_path).glob("*.tmp"))
    assert (config(tmp_path) / "accounts.csv").read_text(encoding="utf-8-sig").startswith("code;")
    for name in CONFIG_FILES[1:]:  # never half-written: still the old content
        assert (config(tmp_path) / name).read_text(encoding="utf-8") == "ancien\n"


def test_round_trip_through_reset_db_defaults(seeded_db, client, tmp_path, monkeypatch):
    reset_db = isolate_reset_db(tmp_path, monkeypatch)
    _write_preserved(tmp_path)
    (config(tmp_path) / "bank_profiles.toml").unlink()  # not a valid profile; the statements use the default
    (config(tmp_path) / "settings.toml").unlink()  # its start date would drop the June rows
    # Every kind of state the config carries: a described rule, a budget target, a manual category
    # with a note, a manual pair, a manual "not a transfer", and explicit transfer markers.
    _upload(client)
    rows = _upload_transfers(client)
    client.post(
        "/api/rules",
        json={
            "category_id": _category_id(client, "bar"),
            "pattern": "GUINNESS",
            "description": "pub du vendredi",
        },
    )
    client.put(f"/api/categories/{_category_id(client, 'bar')}/target", json={"budget_target": 12.5})
    mystery = client.get("/api/transactions", params={"libelle_contains": "MYSTERY"}).json()["items"][0]
    client.patch(
        f"/api/transactions/{mystery['id']}",
        json={"category_id": _category_id(client, "courses"), "note": "remboursé"},
    )
    client.post(
        "/api/transactions/transfer-pair",
        json={
            "transaction_ids": [rows["CARTE 12/06 SUPERMARCHE"]["id"], rows["VIR SEPA RECU /DE AMI"]["id"]]
        },
    )
    client.put(f"/api/transactions/{rows['VIR vers COMPTE JOINT']['id']}/transfer", json={"mode": "none"})
    client.put("/api/transfer-markers", json={"markers": ["VIR"]})
    before = _state(seeded_db)
    assert len(before["overrides"]) == 5  # MYSTERY + the pair's 2 legs + the unpaired 2 legs

    assert client.post("/api/config/export").status_code == 200
    rebuilt = tmp_path / "rebuilt.db"
    reset_db.reset(rebuilt, "defaults", None)

    assert _state(rebuilt) == before


def test_export_categories_csv(seeded_db, tmp_path):
    body = (_export(seeded_db, tmp_path) / "categories.csv").read_text(encoding="utf-8-sig")
    assert body.splitlines()[0] == "path;budget_target"
    assert "fixe / salaire" in body
    assert "variable / sortie / bar" in body


def test_export_rules_csv(seeded_db, tmp_path):
    body = (_export(seeded_db, tmp_path) / "rules.csv").read_text(encoding="utf-8-sig")
    assert body.splitlines()[0] == "category_path;pattern;is_income_anchor;description;account"
    assert "fixe / salaire;EMPLOYEUR;1;;" in body
    assert "variable / sortie / bar;ANGELUS;0;;" in body


def test_export_rules_csv_writes_the_account_of_a_scoped_rule(seeded_db, client, tmp_path):
    client.post(
        "/api/rules",
        json={"category_id": _category_id(client, "bar"), "pattern": "GUINNESS", "account_id": "JOINT"},
    )
    body = (_export(seeded_db, tmp_path) / "rules.csv").read_text(encoding="utf-8-sig")
    assert "variable / sortie / bar;GUINNESS;0;;JOINT" in body


def test_round_trip(seeded_db, client, tmp_path):
    def snapshot(db_path):
        with connect(db_path) as conn:
            paths = sorted(c.path for c in _load_all(conn))
            cat_paths = category_paths(conn)
            rules = sorted(
                (cat_paths[cid], pattern, anchor, description, account_id)
                for cid, pattern, anchor, description, account_id in conn.execute(
                    "SELECT category_id, pattern, is_income_anchor, description, account_id FROM label_rules"
                )
            )
        return paths, rules

    # Give a rule a description and another an account so the round-trip proves both survive.
    client.post(
        "/api/rules",
        json={
            "category_id": _category_id(client, "bar"),
            "pattern": "GUINNESS",
            "is_income_anchor": False,
            "description": "pub du vendredi",
        },
    )
    client.post(
        "/api/rules",
        json={"category_id": _category_id(client, "courses"), "pattern": "PRIMEUR", "account_id": "JOINT"},
    )

    cfg = _export(seeded_db, tmp_path)
    cats_csv, rules_csv = cfg / "categories.csv", cfg / "rules.csv"

    before = snapshot(seeded_db)

    fresh = make_db(tmp_path / "fresh.db")
    import_csv(cats_csv, rules_csv, fresh)

    assert snapshot(fresh) == before


def test_import_rules_skips_an_unknown_account_and_reads_files_without_the_column(tmp_path, capsys):
    cats_csv, rules_csv = tmp_path / "categories.csv", tmp_path / "rules.csv"
    cats_csv.write_text("path;budget_target\nCourses;\n", encoding="utf-8")
    rules_csv.write_text(
        "category_path;pattern;is_income_anchor;description;account\n"
        "Courses;LIDL;0;;JOINT\n"
        "Courses;ALDI;0;;NOPE\n"
        "Courses;CARREFOUR;0;;\n",
        encoding="utf-8",
    )
    fresh = make_db(tmp_path / "fresh.db")
    import_csv(cats_csv, rules_csv, fresh)
    with connect(fresh) as conn:
        assert conn.execute("SELECT pattern, account_id FROM label_rules ORDER BY id").fetchall() == [
            ("LIDL", "JOINT"),
            ("CARREFOUR", None),
        ]
    assert "unknown account: 'NOPE'" in capsys.readouterr().out

    rules_csv.write_text(
        "category_path;pattern;is_income_anchor;description\nCourses;LIDL;0;\n", encoding="utf-8"
    )
    import_csv(cats_csv, rules_csv, fresh)
    with connect(fresh) as conn:
        assert conn.execute("SELECT pattern, account_id FROM label_rules").fetchall() == [("LIDL", None)]


def test_export_overrides_csv(seeded_db, client, tmp_path):
    _upload(client)
    tx = client.get("/api/transactions", params={"uncategorized": True}).json()["items"][0]
    courses = _category_id(client, "courses")
    client.patch(f"/api/transactions/{tx['id']}", json={"category_id": courses})

    body = (_export(seeded_db, tmp_path) / "overrides.csv").read_text(encoding="utf-8-sig")
    assert body.splitlines()[0] == (
        "import_hash;category_path;kind;libelle;note;transfer_pair;"
        "account_id;date_operation;debit_cents;credit_cents;split_category;split_cents"
    )
    line = next(line for line in body.splitlines()[1:] if "MYSTERY SHOP" in line)
    assert ";variable / courses;;MYSTERY SHOP;;;JOINT;2026-06-08;1000;0;;" in line  # manual, no kind, no note


def test_overrides_round_trip(seeded_db, client, tmp_path):
    # Source DB: import, set a manual category + note, and (directly) a manual kind.
    _upload(client)
    mystery = client.get("/api/transactions", params={"uncategorized": True}).json()["items"][0]
    client.patch(
        f"/api/transactions/{mystery['id']}",
        json={"category_id": _category_id(client, "courses"), "note": "remboursé par Léa"},
    )
    with connect(seeded_db) as conn:
        conn.execute("UPDATE transactions SET kind = 'income', kind_manual = 1 WHERE libelle = 'BAR ANGELUS'")

    cfg = _export(seeded_db, tmp_path)
    cats, rules, overrides = cfg / "categories.csv", cfg / "rules.csv", cfg / "overrides.csv"

    # Fresh DB with the same transactions (same hashes), then restore everything.
    fresh = make_db(tmp_path / "fresh.db")
    with TestClient(create_app(fresh)) as fresh_client:
        _upload(fresh_client)
    import_csv(cats, rules, fresh, overrides)

    with connect(fresh) as conn:
        cat = conn.execute(
            "SELECT t.category_manual, c.name, t.note FROM transactions t "
            "LEFT JOIN categories c ON c.id = t.category_id WHERE t.libelle = 'MYSTERY SHOP'"
        ).fetchone()
        assert cat == (1, "courses", "remboursé par Léa")  # note survived the round-trip
        bar = conn.execute(
            "SELECT kind, kind_manual FROM transactions WHERE libelle = 'BAR ANGELUS'"
        ).fetchone()
        assert bar == ("income", 1)
