from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from app.core.config_export import PATH_SEP
from app.core.transfers import TransferMode


class ImportResult(BaseModel):
    account: str
    rows_total: int
    rows_new: int
    rows_before_start: int = Field(
        0, description="Rows valued before the books' or the account's start date, not imported"
    )
    uncategorized_count: int
    balance_warnings: dict[str, float] = Field(
        default_factory=dict,
        description="budget_month -> credit-debit difference of uncategorised rows, when above tolerance",
    )
    profile: str = Field("default", description="Name of the bank profile that parsed the file")
    archived_as: str | None = Field(
        None, description="File name the statement was copied to in inputs/; None if it couldn't be"
    )
    gap_warning: str | None = Field(
        None, description="French warning when the file starts after a hole in its account's data"
    )
    start_warning: str | None = Field(
        None,
        description="French warning when a new account starts late in its budget month, with a suggested start date",
    )


class InputFileResult(BaseModel):
    name: str
    account: str | None
    rows_total: int
    rows_new: int
    profile: str | None
    error: str | None = Field(None, description="Why the file was skipped (French)")
    rows_before_start: int = 0
    gap_warning: str | None = Field(
        None, description="French warning when the file starts after a hole in its account's data"
    )
    start_warning: str | None = None


class InputsImportResult(BaseModel):
    files: list[InputFileResult]
    rows_new: int


class Silence(BaseModel):
    start: str
    end: str
    days: int


class AccountCoverage(BaseModel):
    """What the DB and the inputs/ statements cover for one account (core.inputs.account_coverage)."""

    code: str
    label: str
    first: str | None = Field(description="Value date of the account's first operation in the DB")
    last: str | None
    operations: int
    files: int = Field(description="inputs/ statements of the account with rows since the start date")
    longest_silence: Silence | None = Field(description="Longest stretch without any operation in the DB")
    holes: list[Silence] = Field(description="Days covered by no inputs/ statement, between two of them")


class StatementsExportResult(BaseModel):
    """What « Exporter les opérations en CSV » wrote: `backup_dir` is the `backups/<ts>/` holding
    the `inputs/` folder, None when the DB has no operation."""

    backup_dir: str | None
    files: int
    operations: int


class DataDirStatus(BaseModel):
    """Where the private data lives (api/data_dir.py)."""

    configured: bool = Field(description="False until a data folder is chosen: every other route answers 409")
    path: str | None = Field(description="The data folder, when one is chosen (even if unusable)")
    locked: bool = Field(description="Set by the COMPTA_DATA_DIR variable: the UI cannot change it")
    problem: str | None = Field(description="French reason a chosen folder cannot be used (missing)")


class DataDirSet(BaseModel):
    path: str = Field(description="Absolute path of the data folder; created when missing")


class ConfigExportResult(BaseModel):
    """What « Enregistrer la configuration » wrote to the config dir, and where the files it
    replaced (plus the DB) were backed up first."""

    config_dir: str
    backup_dir: str
    accounts: int
    categories: int
    rules: int
    overrides: int
    transfer_markers: int


class Transaction(BaseModel):
    id: int
    date_operation: str
    date_valeur: str
    budget_month: str
    libelle: str
    debit: float
    credit: float
    account: str
    account_id: str | None = Field(default=None, description="Canonical account code")
    kind: str = Field(description="'income' | 'expense' | 'transfer'")
    category_id: int | None
    category: str | None = Field(default=None, description="Category name, for display")
    category_manual: bool
    note: str | None = Field(default=None, description="Free-text user annotation for a manual assignment")
    rule_id: int | None = Field(default=None, description="Rule that classified this row, if any")
    rule_pattern: str | None = Field(
        default=None, description="Pattern of the matching rule, for provenance display"
    )
    transfer_group_id: int | None = Field(default=None, description="Shared by the two legs of a transfer")
    kind_manual: bool = Field(default=False, description="True when the user decided the transfer status")
    split_category_id: int | None = Field(
        default=None, description="Category of the 2nd part of an operation split across two categories"
    )
    split_category: str | None = Field(default=None, description="Name of the 2nd part's category")
    split_amount: float | None = Field(default=None, description="Amount of the 2nd part (euros, > 0)")
    total: float | None = Field(
        default=None,
        description="The whole operation's amount, set only when debit/credit show one part of a split "
        "(a list filtered by category)",
    )


class TransactionPage(BaseModel):
    items: list[Transaction]
    total: int


class TransactionPatch(BaseModel):
    # Both optional; the router uses model_fields_set to tell "omitted" from "set to null", so a
    # caller can update the category, the note, or both in one PATCH.
    category_id: int | None = None
    note: str | None = None
    # Split: a leaf category + the amount (euros) of the 2nd part, the 1st part keeping the rest.
    # split_category_id null removes the split; sending category_id also drops any existing split.
    split_category_id: int | None = None
    # le: a huge amount would overflow the cents conversion (a 500 instead of a 422).
    split_amount: float | None = Field(default=None, allow_inf_nan=False, le=1_000_000_000)


class TransactionsBulkPatch(BaseModel):
    ids: list[int] = Field(min_length=1, max_length=1000)
    category_id: int | None = Field(description="Leaf category set manually on every row; null clears it")
    note: str | None = None


class CategorySuggestion(BaseModel):
    category_id: int
    count: int = Field(description="Categorised operations backing the suggestion")
    token: str | None = Field(
        description="The deciding word; null when those operations share the whole label"
    )


class TransferCandidate(BaseModel):
    transaction_id: int = Field(description="The group's operation")
    partner: Transaction = Field(description="An operation that could be its other transfer leg")


class UncategorizedGroup(BaseModel):
    key: str = Field(description="Normalised label shared by the group")
    pattern: str = Field(description="Default rule pattern, a substring of every member's label")
    pattern_generic: bool = Field(description="True when the pattern is too generic for a rule")
    count: int
    debit: float
    credit: float
    first_date: str
    last_date: str
    accounts: list[str]
    transactions: list[Transaction] = Field(description="The group's operations, newest first")
    suggestion: CategorySuggestion | None
    transfer_candidates: list[TransferCandidate] = Field(
        description="Possible other legs of the group's operations, likeliest first per operation"
    )


class TransferPairIn(BaseModel):
    transaction_ids: list[int] = Field(min_length=2, max_length=2, description="One debit and one credit")


class TransferModeIn(BaseModel):
    mode: TransferMode = Field(
        description="'transfer' = this row alone is a transfer, 'none' = not a transfer (unpair), "
        "'auto' = back to automatic detection"
    )


class TransferMarkers(BaseModel):
    markers: list[str] = Field(description="Label prefixes of a virement; empty = built-in default")


class TransferMarkersOut(TransferMarkers):
    is_default: bool = Field(description="True when no marker is configured and the default applies")


class CategoryIn(BaseModel):
    name: str = Field(min_length=1)
    parent_id: int | None = Field(default=None, description="null creates a top-level group")

    @field_validator("name")
    @classmethod
    def no_path_separator(cls, name: str) -> str:
        # The config CSVs write a category as its joined path and load it node by node.
        if PATH_SEP in name:
            raise ValueError(f"ne peut pas contenir « {PATH_SEP.strip()} » entre deux espaces")
        return name


class CategoryOut(BaseModel):
    id: int
    name: str
    parent_id: int | None
    path: str = Field(description="Full path for display, e.g. 'variable / sortie / bar'")
    is_root: bool = Field(description="True for top-level groups (parent_id is null)")
    rule_count: int = 0
    budget_target: float | None = Field(
        default=None,
        description="Monthly spending cap in euros (a group's covers its subtree; one per branch); null = none",
    )


class CategoryMoveIn(BaseModel):
    rule_ids: list[int] = Field(default=[], max_length=1000)
    transaction_ids: list[int] = Field(default=[], max_length=1000, description="Manual assignments only")


class CategoryTargetIn(BaseModel):
    # le: a huge amount (or Infinity) would overflow the cents conversion and SQLite's integer.
    budget_target: float | None = Field(
        gt=0, le=1_000_000_000, description="Monthly spending cap in euros; null clears it"
    )


class Account(BaseModel):
    code: str
    label: str
    type: str = Field(description="'checking' or 'savings'")
    sort_order: int
    deposit_pattern: str | None = Field(
        description="External savings only: libellé substring of its deposits"
    )
    aliases: list[str] = Field(description="Other names besides the code and the label (uppercased)")
    start_date: date | None = Field(
        description="Rows of this account valued earlier are not imported; null = no cutoff"
    )
    color: str | None = Field(description="A palette name (db.ACCOUNT_COLORS); null = default by position")


class AccountIn(BaseModel):
    """PUT /api/accounts/{code}: creates the account or updates it (its type never changes)."""

    label: str = Field(min_length=1)
    type: str = Field(description="'checking' or 'savings'")
    deposit_pattern: str | None = None
    aliases: list[str] = Field(default_factory=list)
    start_date: date | None = None
    color: str | None = None


class RuleIn(BaseModel):
    category_id: int
    pattern: str = Field(min_length=1)
    is_income_anchor: bool = False
    description: str | None = None
    account_id: str | None = Field(
        default=None, description="Account code the rule is limited to; null = all accounts"
    )


class RuleConflict(BaseModel):
    rule_id: int
    pattern: str
    category_id: int
    count: int = Field(description="Operations matched by both this rule and the pattern compared with it")


class RuleOut(RuleIn):
    id: int
    operation_count: int = Field(
        default=0, description="Operations this rule classifies (manual ones excluded)"
    )
    debit: float = Field(default=0, description="Sum of those operations' debits, in euros")
    credit: float = Field(default=0, description="Sum of those operations' credits, in euros")
    conflicts: list[RuleConflict] = Field(
        default_factory=list,
        description="Set on create/update: other rules, of another category, matching operations of this pattern",
    )


class RulePreview(BaseModel):
    uncategorized: int = Field(description="Uncategorised operations the new rule would classify")
    conflicts: list[RuleConflict] = Field(
        description="Other rules, of another category, matching operations the new pattern matches"
    )


class RuleIssue(BaseModel):
    kind: Literal["duplicate", "redundant", "conflict", "shadowed", "unused"]
    rule_ids: list[int] = Field(
        description="The other rules involved: the earlier twin, the rules containing this one, the other "
        "side of a conflict, the account rules overriding a shadowed rule; empty for unused"
    )
    count: int = Field(
        description="Operations concerned: those in conflict with the other rule, those a shadowed rule "
        "loses; 0 for the other kinds"
    )
    masked: bool = Field(default=False, description="Shadowed only: the rule keeps no operation at all")


class RecurrenceStatus(BaseModel):
    kind: Literal["missing", "ended", "price_change", "doubled"]
    old_amount: float | None = Field(
        default=None, description="price_change only: the amount before the change"
    )
    new_amount: float | None = Field(
        default=None, description="price_change only: the amount after the change"
    )
    since: str | None = Field(default=None, description="price_change only: value date of the change")


class RecurrenceOperation(BaseModel):
    id: int
    date: str
    amount: float


class Recurrence(BaseModel):
    label: str = Field(description="The most frequent raw label of the flow")
    account_id: str
    side: Literal["debit", "credit"]
    category_id: int | None = Field(description="The majority category, null when unclassified")
    amount_kind: Literal["fixed", "variable"]
    typical_amount: float = Field(description="Median of the latest run (of every amount when variable)")
    last_amount: float
    occurrences: int
    first_date: str
    last_date: str
    next_expected: str | None = Field(description="Null once the flow has ended")
    status: list[RecurrenceStatus]
    last_operations: list[RecurrenceOperation] = Field(description="The last 12, newest first")


class Recurrences(BaseModel):
    items: list[Recurrence] = Field(description="Expenses then income, largest typical amount first")
    monthly_expenses: float = Field(description="Sum of the typical amounts of the fixed, not ended expenses")
    monthly_income: float = Field(description="Sum of the typical amounts of the fixed, not ended income")


class ConflictRule(BaseModel):
    rule_id: int
    pattern: str
    category_id: int


class ConflictedOperation(BaseModel):
    transaction: Transaction
    rules: list[ConflictRule] = Field(description="The rules matching it, of 2+ different categories")


class BudgetLeaf(BaseModel):
    id: int
    name: str = Field(description="A targeted category's path below the top-level group, e.g. 'Sortie / Bar'")
    target: float = Field(description="Monthly target × the number of budget months shown")
    actual: float = Field(
        description="Net spending of the category and its subtree (debits − credits, transfers excluded)"
    )


class BudgetGroup(BudgetLeaf):
    name: str = Field(description="Top-level category name")
    leaves: list[BudgetLeaf]


class BudgetSummary(BaseModel):
    months: int = Field(description="Budget months covered (targets are multiplied by it)")
    target: float
    actual: float
    untargeted: float = Field(description="Expenses (kind='expense' debits) outside any targeted category")
    groups: list[BudgetGroup] = Field(description="Top-level groups with a target, overruns first")
    savings_target: float | None = Field(
        default=None, description="Savings goal (the Épargne group's target) × the months shown"
    )
    income_reference: float = Field(
        default=0, description="Average monthly income over the last 12 complete months, net of refunds"
    )
    savings_actual: float = Field(default=0, description="Net savings of the period (épargne − désépargne)")


class AverageNode(BaseModel):
    id: int
    name: str
    expenses: float = Field(description="Average monthly spending of its net-debit leaves")
    income: float = Field(description="Average monthly income of its net-credit leaves")
    month_expenses: float | None = Field(description="The displayed month's spending (None: all months)")
    month_income: float | None
    target: float | None = Field(description="Own monthly target, else a group's Σ of its children's")
    children: list["AverageNode"]


class AverageUncategorized(BaseModel):
    expenses: float = Field(description="Average monthly uncategorised debits (gross)")
    income: float = Field(description="Average monthly uncategorised credits (gross)")
    month_expenses: float | None
    month_income: float | None


class AverageOffset(BaseModel):
    value: float = Field(description="Average refunds on spending leaves + debits on income leaves")
    month_value: float | None


class AverageSavings(BaseModel):
    account_id: str
    name: str
    epargne: float
    desepargne: float
    month_epargne: float | None
    month_desepargne: float | None


class AverageTotals(BaseModel):
    income: float
    expenses: float
    epargne: float
    desepargne: float
    reste: float


class CategoryAverages(BaseModel):
    months: int = Field(description="Complete budget months averaged (the latest one is excluded)")
    first_month: str | None
    last_month: str | None
    current_month: str | None = Field(description="The latest budget month, still filling, excluded")
    month: str | None = Field(description="The month the month_* values belong to, None for all months")
    totals: AverageTotals = Field(description="The four cards' averages (mean of the history entries)")
    groups: list[AverageNode] = Field(description="Top-level categories, largest first")
    uncategorized: AverageUncategorized
    offset: AverageOffset
    savings: list[AverageSavings]


class Dashboard(BaseModel):
    month: str | None = Field(description="The budget month shown, 'all' for every month, None if no data")
    months_available: list[str]
    months_partial: list[str] = Field(
        default_factory=list,
        description="Months of months_available where an imported checking account had not started: "
        "left out of the monthly averages, flagged « partiel » in the UI",
    )
    income: float
    expenses: float
    epargne: float = Field(default=0.0, description="Net money set aside to savings this month")
    desepargne: float = Field(default=0.0, description="Net money pulled from savings this month")
    reste: float = Field(description="income - expenses - epargne + desepargne; == by_category total")
    by_category: dict[str, Any]
    uncategorized: dict[str, Any]
    transfers: dict[str, Any]
    history: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Per-month {month, income, expenses, epargne, desepargne, reste} oldest-first, for trend/comparison",
    )
    budget: BudgetSummary = Field(description="Spending vs the categories' budget targets")
