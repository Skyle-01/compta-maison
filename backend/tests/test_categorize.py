import pytest

from app.core.categorize import (
    apply_rules,
    averaging_window,
    budget_status,
    category_averages,
    category_tree,
    find_conflicts,
    income_and_expenses,
    monthly_totals,
    transfers_summary,
    uncategorized_balance,
)
from app.core.transfers import recompute_transfers
from app.db import connect
from tests.conftest import cat_id, import_rows


def _categories(db) -> dict[str, str | None]:
    with connect(db) as conn:
        return dict(
            conn.execute(
                "SELECT t.libelle, c.name FROM transactions t LEFT JOIN categories c ON c.id = t.category_id"
            ).fetchall()
        )


def _find(node: dict, name: str) -> dict:
    if node["name"] == name:
        return node
    for child in node["children"]:
        found = _find(child, name)
        if found:
            return found
    return {}


class TestApplyRules:
    def test_substring_match(self, seeded_db):
        import_rows(
            seeded_db,
            ("2026-06-01", "2026-06-01", "VIR EMPLOYEUR SALAIRE", 0, 2500, "PERSO"),
            ("2026-06-02", "2026-06-02", "LOYER", 800, 0, "PERSO"),
        )
        apply_rules(seeded_db)
        cats = _categories(seeded_db)
        assert cats["VIR EMPLOYEUR SALAIRE"] == "salaire"
        assert cats["LOYER"] is None

    def test_multiple_patterns_or_logic(self, seeded_db):
        import_rows(
            seeded_db,
            ("2026-06-01", "2026-06-01", "SUPERMARCHE E.LECLERC", 50, 0, "JOINT"),
            ("2026-06-02", "2026-06-02", "LECLERC EXPRESS", 30, 0, "JOINT"),
            ("2026-06-03", "2026-06-03", "BOULANGERIE", 5, 0, "JOINT"),
        )
        apply_rules(seeded_db)
        cats = _categories(seeded_db)
        assert cats["SUPERMARCHE E.LECLERC"] == "courses"
        assert cats["LECLERC EXPRESS"] == "courses"
        assert cats["BOULANGERIE"] is None

    def test_pattern_is_literal_not_regex(self, seeded_db):
        with connect(seeded_db) as conn:
            conn.execute(
                "INSERT INTO label_rules (category_id, pattern) VALUES (?, 'VIR PRET (ECH)')",
                (cat_id(seeded_db, "courses"),),
            )
        import_rows(
            seeded_db,
            ("2026-06-01", "2026-06-01", "VIR PRET (ECH)", 500, 0, "PERSO"),
            ("2026-06-02", "2026-06-02", "VIR PRET ECH", 200, 0, "PERSO"),
        )
        apply_rules(seeded_db)
        cats = _categories(seeded_db)
        assert cats["VIR PRET (ECH)"] == "courses"
        assert cats["VIR PRET ECH"] is None

    def test_manual_assignment_survives_rerun(self, seeded_db):
        import_rows(seeded_db, ("2026-06-01", "2026-06-01", "SUPERMARCHE", 50, 0, "JOINT"))
        apply_rules(seeded_db)
        with connect(seeded_db) as conn:  # a manual assignment, as PATCH /api/transactions/{id} does
            conn.execute(
                "UPDATE transactions SET category_id = ?, category_manual = 1 WHERE id = 1",
                (cat_id(seeded_db, "bar"),),
            )
        apply_rules(seeded_db)
        with connect(seeded_db) as conn:
            row = conn.execute(
                "SELECT category_id, category_manual FROM transactions WHERE id = 1"
            ).fetchone()
        assert row == (cat_id(seeded_db, "bar"), 1)

    def test_rules_of_different_categories_conflict(self, seeded_db):
        with connect(seeded_db) as conn:
            conn.execute(
                "INSERT INTO label_rules (category_id, pattern) VALUES (?, 'SUPERMARCHE')",
                (cat_id(seeded_db, "bar"),),
            )
        import_rows(seeded_db, ("2026-06-01", "2026-06-01", "SUPERMARCHE", 50, 0, "JOINT"))
        apply_rules(seeded_db)
        assert _categories(seeded_db)["SUPERMARCHE"] is None
        with connect(seeded_db) as conn:
            found = find_conflicts(conn)
        [rules] = found.values()
        assert [(pattern, category_id) for _, pattern, category_id in rules] == [
            ("SUPERMARCHE", cat_id(seeded_db, "courses")),
            ("SUPERMARCHE", cat_id(seeded_db, "bar")),
        ]

    def test_rules_of_the_same_category_do_not_conflict(self, seeded_db):
        with connect(seeded_db) as conn:
            conn.execute(
                "INSERT INTO label_rules (category_id, pattern) VALUES (?, 'SUPER')",
                (cat_id(seeded_db, "courses"),),
            )
        import_rows(seeded_db, ("2026-06-01", "2026-06-01", "SUPERMARCHE", 50, 0, "JOINT"))
        apply_rules(seeded_db)
        assert _categories(seeded_db)["SUPERMARCHE"] == "courses"
        with connect(seeded_db) as conn:
            assert find_conflicts(conn) == {}

    def test_a_manual_assignment_wins_over_a_conflict(self, seeded_db):
        with connect(seeded_db) as conn:
            conn.execute(
                "INSERT INTO label_rules (category_id, pattern) VALUES (?, 'SUPERMARCHE')",
                (cat_id(seeded_db, "bar"),),
            )
        import_rows(seeded_db, ("2026-06-01", "2026-06-01", "SUPERMARCHE", 50, 0, "JOINT"))
        with connect(seeded_db) as conn:
            conn.execute(
                "UPDATE transactions SET category_id = ?, category_manual = 1",
                (cat_id(seeded_db, "courses"),),
            )
        apply_rules(seeded_db)
        assert _categories(seeded_db)["SUPERMARCHE"] == "courses"
        with connect(seeded_db) as conn:
            assert find_conflicts(conn) == {}


class TestAccountRules:
    def _add_rule(self, db, category: str, pattern: str, account_id: str | None) -> None:
        with connect(db) as conn:
            conn.execute(
                "INSERT INTO label_rules (category_id, pattern, account_id) VALUES (?, ?, ?)",
                (cat_id(db, category), pattern, account_id),
            )

    def _by_account(self, db) -> dict[str, str | None]:
        with connect(db) as conn:
            return dict(
                conn.execute(
                    "SELECT t.account_id, c.name FROM transactions t "
                    "LEFT JOIN categories c ON c.id = t.category_id"
                ).fetchall()
            )

    def test_the_same_label_takes_a_category_per_account(self, seeded_db):
        self._add_rule(seeded_db, "bar", "SUPERMARCHE", "PERSO")
        import_rows(
            seeded_db,
            ("2026-06-01", "2026-06-01", "SUPERMARCHE", 50, 0, "PERSO"),
            ("2026-06-01", "2026-06-01", "SUPERMARCHE", 40, 0, "JOINT"),
        )
        apply_rules(seeded_db)
        assert self._by_account(seeded_db) == {"PERSO": "bar", "JOINT": "courses"}
        with connect(seeded_db) as conn:
            assert find_conflicts(conn) == {}  # the account rule overrides the global one

    def test_an_account_rule_wins_whatever_the_rule_ids(self, seeded_db):
        # The global SUPERMARCHE rule has the lowest id; the account rule still wins on its account.
        self._add_rule(seeded_db, "bar", "SUPER", "JOINT")
        import_rows(seeded_db, ("2026-06-01", "2026-06-01", "SUPERMARCHE", 50, 0, "JOINT"))
        apply_rules(seeded_db)
        assert self._by_account(seeded_db) == {"JOINT": "bar"}

    def test_two_rules_of_one_account_conflict_and_never_fall_back_to_a_global_rule(self, seeded_db):
        self._add_rule(seeded_db, "bar", "SUPERMARCHE", "JOINT")
        self._add_rule(seeded_db, "salaire", "SUPERMARCHE", "JOINT")  # any second leaf will do
        import_rows(seeded_db, ("2026-06-01", "2026-06-01", "SUPERMARCHE", 50, 0, "JOINT"))
        apply_rules(seeded_db)
        assert self._by_account(seeded_db) == {"JOINT": None}
        with connect(seeded_db) as conn:
            [rules] = find_conflicts(conn).values()
        assert {category_id for _, _, category_id in rules} == {
            cat_id(seeded_db, "bar"),
            cat_id(seeded_db, "salaire"),
        }  # the global courses rule is not in cause

    def test_an_account_rule_does_not_touch_other_accounts(self, seeded_db):
        self._add_rule(seeded_db, "bar", "BOULANGERIE", "PERSO")
        import_rows(seeded_db, ("2026-06-01", "2026-06-01", "BOULANGERIE", 5, 0, "JOINT"))
        apply_rules(seeded_db)
        assert self._by_account(seeded_db) == {"JOINT": None}


class TestCategoryTree:
    def test_parent_sums_children(self, seeded_db):
        import_rows(
            seeded_db,
            ("2026-06-01", "2026-06-01", "VIR EMPLOYEUR", 0, 2500, "PERSO"),
            ("2026-06-02", "2026-06-02", "SUPERMARCHE", 60, 0, "JOINT"),
            ("2026-06-03", "2026-06-03", "BAR ANGELUS", 20, 0, "PERSO"),
        )
        apply_rules(seeded_db)
        tree = category_tree(seeded_db, "2026-06")

        assert tree["name"] == "total"
        assert tree["balance"] == 2500 - 60 - 20

        income, expenses = income_and_expenses(seeded_db, "2026-06")
        assert income == 2500
        assert expenses == 80

        sortie = _find(tree, "sortie")
        assert _find(sortie, "bar")["debit"] == 20
        assert sortie["debit"] == 20  # parent sums its children
        assert _find(tree, "variable")["debit"] == 80

    def test_exact_cents_arithmetic(self, seeded_db):
        # 0.1 + 0.2 style float traps must not leak into totals
        import_rows(
            seeded_db,
            ("2026-06-01", "2026-06-01", "SUPERMARCHE A", 0.10, 0, "JOINT"),
            ("2026-06-02", "2026-06-02", "SUPERMARCHE B", 0.20, 0, "JOINT"),
        )
        apply_rules(seeded_db)
        tree = category_tree(seeded_db, "2026-06")
        assert _find(tree, "courses")["debit"] == 0.3

    def test_month_filter(self, seeded_db):
        import_rows(
            seeded_db,
            ("2026-05-10", "2026-05-10", "SUPERMARCHE", 100, 0, "JOINT"),
            ("2026-06-10", "2026-06-10", "SUPERMARCHE", 60, 0, "JOINT"),
        )
        apply_rules(seeded_db)
        tree = category_tree(seeded_db, "2026-06")
        assert tree["debit"] == 60


class TestUncategorizedBalance:
    def test_balanced_transfers(self, seeded_db):
        import_rows(
            seeded_db,
            ("2026-06-01", "2026-06-01", "VIR INTERNE", 100, 0, "PERSO"),
            ("2026-06-01", "2026-06-01", "VIR INTERNE RECU", 0, 100, "JOINT"),
        )
        apply_rules(seeded_db)
        stats = uncategorized_balance(seeded_db, "2026-06")
        assert stats["count"] == 2
        assert stats["balanced"] is True

    def test_unbalanced_flags_warning(self, seeded_db):
        import_rows(seeded_db, ("2026-06-01", "2026-06-01", "MYSTERY", 42, 0, "PERSO"))
        apply_rules(seeded_db)
        stats = uncategorized_balance(seeded_db, "2026-06")
        assert stats["balanced"] is False
        assert stats["difference"] == -42


class TestUncategorizedTreeNode:
    def test_uncategorised_node_matches_balance(self, seeded_db):
        import_rows(seeded_db, ("2026-06-01", "2026-06-01", "MYSTERY SHOP", 42, 0, "PERSO"))
        apply_rules(seeded_db)
        tree = category_tree(seeded_db, "2026-06")
        node = _find(tree, "uncategorised")
        assert node["balance"] == uncategorized_balance(seeded_db, "2026-06")["difference"]
        assert node["balance"] == -42


class TestSavingsTreeNodes:
    """Savings movements surface as derived leaves: money saved under 'Épargne', money dipped
    into under 'Déficit'. Nets are bucketed per account-month."""

    def test_deposit_is_epargne_leaf(self, db):
        # LIVRET is the seeded type='savings' account (label "Livret A").
        import_rows(db, ("2026-06-10", "2026-06-10", "VIR de COMPTE", 0, 500, "LIVRET"))
        tree = category_tree(db, "2026-06")
        epargne = _find(tree, "Épargne")
        leaf = _find(epargne, "Livret A")
        assert epargne and leaf["balance"] == -500  # outflow (debit)
        assert leaf["account_id"] == "LIVRET"  # so the UI can list that account's operations
        assert _find(tree, "Déficit") == {}  # net positive -> no désépargne

    def test_nests_under_existing_epargne_category(self, db):
        # The derived leaf joins the real 'Épargne' group instead of spawning a 2nd top node.
        with connect(db) as conn:
            conn.execute("INSERT INTO categories (name, parent_id) VALUES ('Épargne', NULL)")
        import_rows(db, ("2026-06-10", "2026-06-10", "VIR de COMPTE", 0, 500, "LIVRET"))
        tree = category_tree(db, "2026-06")
        tops = [c["name"] for c in tree["children"]]
        assert tops.count("Épargne") == 1  # single épargne group
        assert _find(_find(tree, "Épargne"), "Livret A")["balance"] == -500

    def test_withdrawal_is_desepargne_leaf(self, db):
        import_rows(db, ("2026-06-10", "2026-06-10", "RETRAIT LIVRET", 200, 0, "LIVRET"))
        tree = category_tree(db, "2026-06")
        leaf = _find(_find(tree, "Déficit"), "Livret A")
        assert leaf["balance"] == 200  # inflow (credit)
        assert leaf["account_id"] == "LIVRET"
        assert _find(tree, "Épargne") == {}

    def test_nets_per_month_to_one_sign(self, db):
        # A deposit and a withdrawal in the same month cancel; only the net épargne shows.
        import_rows(
            db,
            ("2026-06-05", "2026-06-05", "VIR de COMPTE", 0, 500, "LIVRET"),
            ("2026-06-20", "2026-06-20", "RETRAIT LIVRET", 200, 0, "LIVRET"),
        )
        tree = category_tree(db, "2026-06")
        assert _find(_find(tree, "Épargne"), "Livret A")["balance"] == -300
        assert _find(tree, "Déficit") == {}

    def test_aggregate_view_shows_both_sides(self, db):
        # Saved in May, dipped in June: the all-months view surfaces both, instead of netting
        # them to one number (the bug where désépargne "disappeared").
        import_rows(
            db,
            ("2026-05-10", "2026-05-10", "VIR de COMPTE", 0, 500, "LIVRET"),
            ("2026-06-20", "2026-06-20", "RETRAIT LIVRET", 200, 0, "LIVRET"),
        )
        tree = category_tree(db)  # all months
        assert _find(_find(tree, "Épargne"), "Livret A")["balance"] == -500
        assert _find(_find(tree, "Déficit"), "Livret A")["balance"] == 200

    def test_external_savings_deposit(self, db):
        # ENFANT is an external savings account: no statement of its own, deposits detected by
        # the 'VERS LIVRET ENFANT' libellé on a checking account.
        import_rows(db, ("2026-06-10", "2026-06-10", "VERS LIVRET ENFANT", 25, 0, "JOINT"))
        recompute_transfers(db)
        # The deposit drops out of expenses, exactly like a Livret A transfer.
        _income, expenses = income_and_expenses(db, "2026-06")
        assert expenses == 0
        with connect(db) as conn:
            assert conn.execute("SELECT kind FROM transactions").fetchone()[0] == "transfer"
        tree = category_tree(db, "2026-06")
        leaf = _find(_find(tree, "Épargne"), "Livret enfant")
        assert leaf["balance"] == -25  # outflow to savings
        assert leaf["libelle_match"] == "VERS LIVRET ENFANT"  # external -> drill down by libellé
        assert "account_id" not in leaf

    def test_external_savings_deposit_matches_any_case(self, db):
        import_rows(db, ("2026-06-10", "2026-06-10", "vers Livret Enfant", 25, 0, "JOINT"))
        recompute_transfers(db)
        assert income_and_expenses(db, "2026-06") == (0.0, 0.0)
        assert _find(_find(category_tree(db, "2026-06"), "Épargne"), "Livret enfant")["balance"] == -25

    def test_single_legged_savings_excluded_from_transfers_summary(self, db):
        # A paired internal transfer (PERSO -> LIVRET) plus a single-legged external-savings
        # deposit. Only the paired one is an "internal transfer"; both stay out of real flows.
        import_rows(
            db,
            ("2026-06-10", "2026-06-10", "VIR vers LIVRET", 500, 0, "PERSO"),
            ("2026-06-11", "2026-06-11", "VIR de COMPTE", 0, 500, "LIVRET"),
            ("2026-06-12", "2026-06-12", "VERS LIVRET ENFANT", 25, 0, "JOINT"),
        )
        recompute_transfers(db)
        assert transfers_summary(db, "2026-06") == {"count": 1, "total": 500.0}  # paired only
        assert income_and_expenses(db, "2026-06") == (0.0, 0.0)  # both excluded from real flows

    def test_external_savings_withdrawal_is_desepargne(self, db):
        # Contrived but locks the external Σdebit−Σcredit sign: a credit matching the pattern
        # nets negative, so the account surfaces under Déficit (money came back out of savings).
        import_rows(db, ("2026-06-10", "2026-06-10", "VERS LIVRET ENFANT retour", 0, 25, "JOINT"))
        recompute_transfers(db)
        tree = category_tree(db, "2026-06")
        leaf = _find(_find(tree, "Déficit"), "Livret enfant")
        assert leaf["balance"] == 25  # inflow (credit)
        assert leaf["libelle_match"] == "VERS LIVRET ENFANT"
        assert _find(tree, "Épargne") == {}

    def test_external_savings_ignores_imported_savings_rows(self, db):
        # A LIVRET row whose libellé contains the ENFANT pattern (interest) is LIVRET's own income:
        # it neither lowers the ENFANT deposit nor leaves the income, so epargne = 1.00 + 0.20.
        import_rows(
            db,
            ("2026-05-10", "2026-05-10", "VERS LIVRET ENFANT", 1, 0, "PERSO"),
            ("2026-05-12", "2026-05-12", "INTERETS VERS LIVRET ENFANT", 0, 0.2, "LIVRET"),
        )
        recompute_transfers(db)
        tree = category_tree(db, "2026-05")
        assert _find(_find(tree, "Épargne"), "Livret enfant")["balance"] == -1
        assert _find(_find(tree, "Épargne"), "Livret A")["balance"] == -0.2
        assert income_and_expenses(db, "2026-05") == (0.2, 0.0)
        assert monthly_totals(db)[0]["epargne"] == 1.2

    def test_checking_movements_are_not_savings(self, db):
        import_rows(db, ("2026-06-10", "2026-06-10", "SALAIRE", 0, 500, "PERSO"))
        tree = category_tree(db, "2026-06")
        assert _find(tree, "Épargne") == {} and _find(tree, "Déficit") == {}


class TestMonthlyTotals:
    """The per-month trend series feeding the dashboard sparkline and card deltas."""

    def test_per_month_oldest_first_matches_single_month(self, seeded_db):
        import_rows(
            seeded_db,
            ("2026-05-10", "2026-05-10", "VIR EMPLOYEUR", 0, 2000, "PERSO"),
            ("2026-05-12", "2026-05-12", "SUPERMARCHE", 100, 0, "JOINT"),
            ("2026-06-10", "2026-06-10", "VIR EMPLOYEUR", 0, 2500, "PERSO"),
            ("2026-06-12", "2026-06-12", "BAR ANGELUS", 20, 0, "PERSO"),
        )
        apply_rules(seeded_db)
        rows = monthly_totals(seeded_db)
        assert [r["month"] for r in rows] == ["2026-05", "2026-06"]  # oldest first
        may = rows[0]
        assert (may["income"], may["expenses"]) == (2000, 100)
        assert (may["income"], may["expenses"]) == income_and_expenses(seeded_db, "2026-05")

    def test_reste_includes_savings_and_matches_tree_total(self, seeded_db):
        import_rows(
            seeded_db,
            ("2026-06-10", "2026-06-10", "VIR EMPLOYEUR", 0, 2500, "PERSO"),
            ("2026-06-11", "2026-06-11", "VIR vers LIVRET", 500, 0, "PERSO"),
            ("2026-06-12", "2026-06-12", "VIR de COMPTE", 0, 500, "LIVRET"),
            ("2026-06-13", "2026-06-13", "BAR ANGELUS", 20, 0, "PERSO"),
        )
        apply_rules(seeded_db)
        recompute_transfers(seeded_db)  # pairs the LIVRET leg out of income/expenses
        row = next(r for r in monthly_totals(seeded_db) if r["month"] == "2026-06")
        assert (row["epargne"], row["desepargne"]) == (500, 0)
        assert row["reste"] == round(row["income"] - row["expenses"] - row["epargne"] + row["desepargne"], 2)
        assert row["reste"] == category_tree(seeded_db, "2026-06")["balance"]


def _set_target(db, name: str, cents: int | None) -> None:
    with connect(db) as conn:
        conn.execute("UPDATE categories SET budget_target_cents = ? WHERE name = ?", (cents, name))


class TestBudgetStatus:
    """Spending vs the categories' monthly budget targets (the dashboard Budget section)."""

    def test_net_spending_grouping_and_order(self, seeded_db):
        _set_target(seeded_db, "courses", 10000)
        _set_target(seeded_db, "bar", 1000)
        import_rows(
            seeded_db,
            ("2026-06-05", "2026-06-05", "VIR EMPLOYEUR", 0, 2500, "PERSO"),
            ("2026-06-06", "2026-06-06", "SUPERMARCHE", 80, 0, "JOINT"),
            ("2026-06-07", "2026-06-07", "SUPERMARCHE REMBOURSEMENT", 0, 10, "JOINT"),
            ("2026-06-08", "2026-06-08", "BAR ANGELUS", 15, 0, "PERSO"),
            ("2026-06-09", "2026-06-09", "MYSTERY SHOP", 7, 0, "PERSO"),
        )
        apply_rules(seeded_db)
        status = budget_status(seeded_db, "2026-06")
        # Salaire has no target, so the fixe group (and its income) never shows up.
        assert [g["name"] for g in status["groups"]] == ["variable"]
        variable = status["groups"][0]
        assert (variable["target"], variable["actual"]) == (110, 85)  # the refund lowers courses
        # Overruns first; deeper leaves carry their path below the group.
        assert [(leaf["name"], leaf["target"], leaf["actual"]) for leaf in variable["leaves"]] == [
            ("sortie / bar", 10, 15),
            ("courses", 100, 70),
        ]
        assert (status["months"], status["target"], status["actual"]) == (1, 110, 85)
        assert status["untargeted"] == 7  # MYSTERY SHOP; the salary is income, not an expense

    def test_transfers_excluded_and_empty_leaf_shown(self, seeded_db):
        _set_target(seeded_db, "courses", 10000)
        _set_target(seeded_db, "bar", 1000)
        import_rows(seeded_db, ("2026-06-06", "2026-06-06", "SUPERMARCHE", 80, 0, "JOINT"))
        apply_rules(seeded_db)
        with connect(seeded_db) as conn:
            conn.execute("UPDATE transactions SET kind = 'transfer'")
        leaves = budget_status(seeded_db, "2026-06")["groups"][0]["leaves"]
        assert {leaf["name"]: leaf["actual"] for leaf in leaves} == {"courses": 0, "sortie / bar": 0}

    def test_all_months_multiplies_the_target(self, seeded_db):
        _set_target(seeded_db, "courses", 10000)
        import_rows(
            seeded_db,
            ("2026-05-06", "2026-05-06", "SUPERMARCHE", 80, 0, "JOINT"),
            ("2026-06-06", "2026-06-06", "SUPERMARCHE", 150, 0, "JOINT"),
        )
        apply_rules(seeded_db)
        status = budget_status(seeded_db, None, 2)
        assert (status["months"], status["target"], status["actual"]) == (2, 200, 230)
        assert budget_status(seeded_db, "2026-05")["actual"] == 80

    def test_top_level_leaf_is_its_own_group(self, seeded_db):
        with connect(seeded_db) as conn:
            conn.execute(
                "INSERT INTO categories (name, parent_id, budget_target_cents) VALUES ('voyage', NULL, 5000)"
            )
        status = budget_status(seeded_db, "2026-06")
        assert status["groups"] == [
            {"id": cat_id(seeded_db, "voyage"), "name": "voyage", "target": 50, "actual": 0, "leaves": []}
        ]

    def test_group_target_covers_its_subtree(self, seeded_db):
        _set_target(seeded_db, "sortie", 5000)  # a sub-group: bar (and any sibling) count
        _set_target(seeded_db, "courses", 10000)
        import_rows(
            seeded_db,
            ("2026-06-06", "2026-06-06", "SUPERMARCHE", 80, 0, "JOINT"),
            ("2026-06-08", "2026-06-08", "BAR ANGELUS", 15, 0, "PERSO"),
            ("2026-06-09", "2026-06-09", "BAR ANGELUS", 30, 0, "PERSO"),
            ("2026-06-09", "2026-06-09", "MYSTERY SHOP", 7, 0, "PERSO"),
        )
        apply_rules(seeded_db)
        status = budget_status(seeded_db, "2026-06")
        variable = status["groups"][0]
        assert [(leaf["name"], leaf["target"], leaf["actual"]) for leaf in variable["leaves"]] == [
            ("sortie", 50, 45),
            ("courses", 100, 80),
        ]
        assert (variable["target"], variable["actual"]) == (150, 125)
        assert status["untargeted"] == 7

    def test_targeted_top_level_group(self, seeded_db):
        _set_target(seeded_db, "variable", 20000)
        import_rows(
            seeded_db,
            ("2026-06-06", "2026-06-06", "SUPERMARCHE", 80, 0, "JOINT"),
            ("2026-06-08", "2026-06-08", "BAR ANGELUS", 15, 0, "PERSO"),
        )
        apply_rules(seeded_db)
        status = budget_status(seeded_db, "2026-06")
        assert status["groups"] == [
            {
                "id": cat_id(seeded_db, "variable"),
                "name": "variable",
                "target": 200,
                "actual": 95,
                "leaves": [],
            }
        ]
        assert status["untargeted"] == 0

    def test_savings_goal_covers_no_spending(self, seeded_db):
        # The target of the top-level Épargne is a monthly floor (the savings goal), not a cap: an
        # expense classed straight under it stays in `untargeted`, with or without the goal.
        with connect(seeded_db) as conn:
            conn.execute(
                "INSERT INTO categories (name, parent_id, budget_target_cents) VALUES ('Épargne', NULL, 30000)"
            )
        import_rows(seeded_db, ("2026-06-06", "2026-06-06", "VIREMENT BOURSE", 200, 0, "JOINT"))
        with connect(seeded_db) as conn:
            conn.execute(
                "UPDATE transactions SET category_id = ?, category_manual = 1",
                (cat_id(seeded_db, "Épargne"),),
            )
        status = budget_status(seeded_db, "2026-06")
        assert (status["groups"], status["savings_target"], status["untargeted"]) == ([], 300, 200)

    def test_zero_target_does_not_divide_by_zero(self, seeded_db):
        _set_target(seeded_db, "courses", 10000)
        _set_target(seeded_db, "bar", 1000)
        status = budget_status(seeded_db, None, 0)
        assert status["target"] == 0
        assert [leaf["name"] for leaf in status["groups"][0]["leaves"]] == ["courses", "sortie / bar"]

    def test_no_targets(self, seeded_db):
        import_rows(seeded_db, ("2026-06-06", "2026-06-06", "SUPERMARCHE", 80, 0, "JOINT"))
        apply_rules(seeded_db)
        status = budget_status(seeded_db, "2026-06")
        assert (status["groups"], status["target"], status["untargeted"]) == ([], 0, 80)


class TestCategoryAverages:
    """Average month per category over the complete budget months (« Moyennes mensuelles »)."""

    @staticmethod
    def _seed(db) -> None:
        _set_target(db, "courses", 10000)
        _set_target(db, "bar", 1000)
        import_rows(
            db,
            ("2026-03-05", "2026-03-05", "VIR EMPLOYEUR", 0, 2000, "PERSO"),
            ("2026-03-06", "2026-03-06", "SUPERMARCHE", 300, 0, "JOINT"),
            ("2026-03-07", "2026-03-07", "MYSTERY SHOP", 50, 0, "PERSO"),
            ("2026-04-05", "2026-04-05", "VIR EMPLOYEUR", 0, 2000, "PERSO"),
            # April's refund exceeds April's shopping: courses stays a spending leaf over the window.
            ("2026-04-06", "2026-04-06", "SUPERMARCHE", 20, 0, "JOINT"),
            ("2026-04-07", "2026-04-07", "SUPERMARCHE REMBOURSEMENT", 0, 30, "JOINT"),
            ("2026-05-05", "2026-05-05", "VIR EMPLOYEUR", 0, 2100, "PERSO"),
            ("2026-05-06", "2026-05-06", "SUPERMARCHE", 100, 0, "JOINT"),
            ("2026-05-07", "2026-05-07", "BAR ANGELUS", 60, 0, "PERSO"),
            ("2026-05-08", "2026-05-08", "MYSTERY REFUND", 0, 10, "PERSO"),
            ("2026-05-09", "2026-05-09", "VIR vers LIVRET", 300, 0, "PERSO"),
            ("2026-05-09", "2026-05-09", "VIR de COMPTE", 0, 300, "LIVRET"),
            # June is the latest budget month, still filling: never averaged.
            ("2026-06-05", "2026-06-05", "VIR EMPLOYEUR", 0, 2200, "PERSO"),
            ("2026-06-06", "2026-06-06", "SUPERMARCHE", 500, 0, "JOINT"),
            ("2026-06-07", "2026-06-07", "BAR ANGELUS", 400, 0, "PERSO"),
        )
        apply_rules(db)
        recompute_transfers(db)

    @staticmethod
    def _group(averages: dict, name: str) -> dict:
        return next(g for g in averages["groups"] if g["name"] == name)

    def test_window_excludes_the_latest_month(self):
        months = ["2026-03", "2026-04", "2026-05", "2026-06"]
        assert averaging_window(months, None) == ["2026-03", "2026-04", "2026-05"]
        assert averaging_window(months, 2) == ["2026-04", "2026-05"]
        assert averaging_window(months, 12) == ["2026-03", "2026-04", "2026-05"]
        assert averaging_window(["2026-06"], 3) == averaging_window([], None) == []

    def test_group_own_target(self, seeded_db):
        self._seed(seeded_db)
        _set_target(seeded_db, "courses", None)
        _set_target(seeded_db, "bar", None)
        _set_target(seeded_db, "variable", 20000)
        variable = self._group(category_averages(seeded_db, 3, "2026-06"), "variable")
        assert variable["target"] == 200  # its own, not a Σ of its (untargeted) children
        assert _find(variable, "courses")["target"] is None

    def test_sides_offset_and_reconciliation(self, seeded_db):
        self._seed(seeded_db)
        avg = category_averages(seeded_db, 3, "2026-06")
        assert (avg["months"], avg["first_month"], avg["last_month"]) == (3, "2026-03", "2026-05")
        assert avg["current_month"] == "2026-06"
        groups = {g["name"]: g for g in avg["groups"]}
        variable = groups["variable"]
        courses = _find(variable, "courses")
        # (300 + 20 + 100 − 30) / 3: the refund lowers courses, which stays on the spending side.
        assert (courses["expenses"], courses["income"], courses["target"]) == (130, 0, 100)
        assert (variable["expenses"], variable["target"]) == (150, 110)  # + bar 60 / 3; Σ targets
        assert groups["fixe"]["income"] == round(6100 / 3, 2)
        assert avg["uncategorized"]["expenses"] == round(50 / 3, 2)
        assert avg["uncategorized"]["income"] == round(10 / 3, 2)
        assert avg["offset"]["value"] == 10  # the 30 € refund, netted inside courses
        totals = avg["totals"]
        assert (totals["income"], totals["expenses"]) == (round(6140 / 3, 2), round(530 / 3, 2))
        assert avg["savings"] == [
            {
                "account_id": "LIVRET",
                "name": "Livret A",
                "epargne": 100,
                "desepargne": 0,
                "month_epargne": 0,
                "month_desepargne": 0,
            }
        ]
        assert (totals["epargne"], totals["desepargne"], totals["reste"]) == (100, 0, 1770)
        # The rows add up to the cards (up to a cent of rounding per row).
        spent = sum(g["expenses"] for g in avg["groups"]) + avg["uncategorized"]["expenses"]
        earned = sum(g["income"] for g in avg["groups"]) + avg["uncategorized"]["income"]
        assert spent + avg["offset"]["value"] == pytest.approx(totals["expenses"], abs=0.02)
        assert earned + avg["offset"]["value"] == pytest.approx(totals["income"], abs=0.02)

    def test_displayed_month_values(self, seeded_db):
        self._seed(seeded_db)
        variable = self._group(category_averages(seeded_db, 3, "2026-06"), "variable")
        assert (variable["month_expenses"], _find(variable, "bar")["month_expenses"]) == (900, 400)
        april = category_averages(seeded_db, 3, "2026-04")
        # April alone nets a credit on courses, but the window side holds: a negative spending.
        assert _find(self._group(april, "variable"), "courses")["month_expenses"] == -10
        assert april["offset"]["month_value"] == 30
        every = category_averages(seeded_db, None, None)
        assert every["months"] == 3
        assert every["groups"][0]["month_expenses"] is None and every["offset"]["month_value"] is None

    def test_shorter_window(self, seeded_db):
        self._seed(seeded_db)
        avg = category_averages(seeded_db, 1, None)
        assert (avg["months"], avg["first_month"], avg["last_month"]) == (1, "2026-05", "2026-05")
        variable = self._group(avg, "variable")
        assert (_find(variable, "courses")["expenses"], _find(variable, "bar")["expenses"]) == (100, 60)

    def test_splits_over_several_months_move_the_part_and_keep_the_cards(self, seeded_db):
        self._seed(seeded_db)
        before = category_averages(seeded_db, 3, "2026-05")
        with connect(seeded_db) as conn:
            # A manual operation with a 2nd part in bar: 90 of March's 300 and 40 of May's 100.
            for date, part in (("2026-03-06", 9000), ("2026-05-06", 4000)):
                tx_id = conn.execute(
                    "SELECT id FROM transactions WHERE date_valeur = ? AND libelle = 'SUPERMARCHE'", (date,)
                ).fetchone()[0]
                conn.execute(
                    "UPDATE transactions SET category_manual = 1, rule_id = NULL WHERE id = ?", (tx_id,)
                )
                conn.execute(
                    "INSERT INTO transaction_splits (transaction_id, category_id, amount_cents) VALUES (?, ?, ?)",
                    (tx_id, cat_id(seeded_db, "bar"), part),
                )
        after = category_averages(seeded_db, 3, "2026-05")
        variable = self._group(after, "variable")
        courses, bar = _find(variable, "courses"), _find(variable, "bar")
        # courses: (300 − 90 + 20 + 100 − 40 − 30) / 3, bar: (60 + 90 + 40) / 3.
        assert (courses["expenses"], bar["expenses"]) == (round(260 / 3, 2), round(190 / 3, 2))
        assert (courses["month_expenses"], bar["month_expenses"]) == (60, 100)  # May alone
        assert variable["expenses"] == self._group(before, "variable")["expenses"] == 150
        assert after["totals"] == before["totals"] and after["offset"] == before["offset"]

    def test_no_complete_month(self, seeded_db):
        import_rows(seeded_db, ("2026-06-06", "2026-06-06", "SUPERMARCHE", 80, 0, "JOINT"))
        apply_rules(seeded_db)
        avg = category_averages(seeded_db, 6, "2026-06")
        assert (avg["months"], avg["first_month"], avg["totals"]["expenses"]) == (0, None, 0)
        assert _find(self._group(avg, "variable"), "courses")["month_expenses"] == 80
