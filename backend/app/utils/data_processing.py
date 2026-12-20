import logging

import numpy as np
import pandas as pd

TRANSACTION_COLUMNS = (
    "transaction_id",
    "user_id",
    "transaction_date",
    "transaction_type",
    "category",
    "subcategory",
    "description",
    "amount_cents",
    "payment_method",
    "currency",
    "transaction_status",
)

REQUIRED_COLUMNS = (
    "transaction_id",
    "user_id",
    "transaction_date",
    "transaction_type",
    "category",
    "amount_cents",
    "currency",
    "transaction_status",
)

OPTIONAL_DEFAULTS = {
    "subcategory": "Unspecified",
    "description": "No description",
    "payment_method": "Unspecified",
}

INCOME_CATEGORIES = (
    "Salary",
    "Freelance Income",
    "Investments",
    "Rental Income",
    "Other Income",
)

EXPENSE_CATEGORIES = (
    "Housing",
    "Groceries",
    "Transportation",
    "Utilities",
    "Healthcare",
    "Education",
    "Entertainment",
    "Shopping",
    "Dining",
    "Insurance",
    "Travel",
)

TRANSACTION_TYPES = frozenset(("income", "expense"))
TRANSACTION_STATUSES = frozenset(("completed", "pending", "reversed"))
CATEGORIES = frozenset(INCOME_CATEGORIES + EXPENSE_CATEGORIES)

_CATEGORY_LOOKUP = {category.casefold(): category for category in CATEGORIES}
_REQUIRED_TEXT_COLUMNS = (
    "transaction_id",
    "user_id",
    "transaction_type",
    "category",
    "currency",
    "transaction_status",
)
_LOGGER = logging.getLogger(__name__)


def find_duplicate_transaction_ids(transactions: pd.DataFrame) -> set[str]:
    if "transaction_id" not in transactions.columns:
        raise ValueError("transactions must include a transaction_id column")

    ids = transactions["transaction_id"].dropna().astype("string").str.strip()
    ids = ids.loc[ids.ne("")]
    return set(ids.loc[ids.duplicated(keep=False)].tolist())


def validate_transactions(transactions: pd.DataFrame) -> None:
    if not isinstance(transactions, pd.DataFrame):
        raise TypeError("transactions must be a pandas DataFrame")

    missing_columns = sorted(set(TRANSACTION_COLUMNS) - set(transactions.columns))
    if missing_columns:
        raise ValueError(f"missing transaction columns: {', '.join(missing_columns)}")
    if transactions.empty:
        return

    issues: list[str] = []
    for column in REQUIRED_COLUMNS:
        if transactions[column].isna().any():
            issues.append(f"{column} contains missing values")
    for column in _REQUIRED_TEXT_COLUMNS:
        values = transactions[column].astype("string").str.strip()
        if values.eq("").fillna(False).any():
            issues.append(f"{column} contains blank values")

    if transactions["transaction_id"].duplicated().any():
        issues.append("transaction_id values must be unique")
    if not transactions["transaction_type"].isin(TRANSACTION_TYPES).all():
        issues.append("transaction_type must be income or expense")
    if not transactions["transaction_status"].isin(TRANSACTION_STATUSES).all():
        issues.append("transaction_status must be completed, pending, or reversed")
    if not transactions["category"].isin(CATEGORIES).all():
        issues.append("category contains unsupported values")
    income_categories = transactions["transaction_type"].eq("income")
    expense_categories = transactions["transaction_type"].eq("expense")
    if not transactions.loc[income_categories, "category"].isin(INCOME_CATEGORIES).all():
        issues.append("income transactions must use an income category")
    if not transactions.loc[expense_categories, "category"].isin(EXPENSE_CATEGORIES).all():
        issues.append("expense transactions must use an expense category")

    dates = pd.to_datetime(transactions["transaction_date"], errors="coerce", utc=True)
    if dates.isna().any():
        issues.append("transaction_date contains invalid values")

    amounts = pd.to_numeric(transactions["amount_cents"], errors="coerce")
    valid_amounts = (
        amounts.notna()
        & np.isfinite(amounts)
        & amounts.mod(1).eq(0)
        & amounts.gt(0)
    )
    if not valid_amounts.all():
        issues.append("amount_cents must contain positive whole-number cents")

    currencies = transactions["currency"].astype("string")
    if not currencies.str.fullmatch(r"[A-Z]{3}").fillna(False).all():
        issues.append("currency must be a three-letter uppercase code")
    if currencies.nunique(dropna=True) > 1:
        issues.append("transactions must use a single currency for analytics")

    if issues:
        raise ValueError("invalid transactions: " + "; ".join(issues))


def clean_transactions(transactions: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(transactions, pd.DataFrame):
        raise TypeError("transactions must be a pandas DataFrame")
    if transactions.empty and len(transactions.columns) == 0:
        empty = pd.DataFrame(
            {
                column: pd.Series(
                    dtype=(
                        "datetime64[ns]"
                        if column == "transaction_date"
                        else "int64"
                        if column == "amount_cents"
                        else "string"
                    )
                )
                for column in TRANSACTION_COLUMNS
            }
        )
        validate_transactions(empty)
        return empty

    missing_columns = sorted(set(REQUIRED_COLUMNS) - set(transactions.columns))
    if missing_columns:
        raise ValueError(
            f"missing required transaction columns: {', '.join(missing_columns)}"
        )

    cleaned = transactions.copy()
    filled_optional_values = 0
    for column, default_value in OPTIONAL_DEFAULTS.items():
        if column not in cleaned.columns:
            cleaned[column] = default_value

    text_columns = (
        *_REQUIRED_TEXT_COLUMNS,
        *OPTIONAL_DEFAULTS.keys(),
    )
    for column in text_columns:
        cleaned[column] = cleaned[column].astype("string").str.strip()
        cleaned[column] = cleaned[column].replace("", pd.NA)

    cleaned["transaction_type"] = cleaned["transaction_type"].str.lower()
    cleaned["transaction_status"] = cleaned["transaction_status"].str.lower()
    cleaned["currency"] = cleaned["currency"].str.upper()
    cleaned["category"] = cleaned["category"].str.casefold().map(_CATEGORY_LOOKUP)
    cleaned["transaction_date"] = (
        pd.to_datetime(cleaned["transaction_date"], errors="coerce", utc=True)
        .dt.tz_convert(None)
        .dt.normalize()
    )
    filled_optional_values += sum(
        int(cleaned[column].isna().sum())
        for column in OPTIONAL_DEFAULTS
    )

    amounts = pd.to_numeric(cleaned["amount_cents"], errors="coerce")
    valid_amounts = (
        amounts.notna()
        & np.isfinite(amounts)
        & amounts.mod(1).eq(0)
        & amounts.gt(0)
    )
    required_values_present = cleaned[list(REQUIRED_COLUMNS)].notna().all(axis=1)
    category_matches_type = (
        cleaned["transaction_type"].eq("income")
        & cleaned["category"].isin(INCOME_CATEGORIES)
    ) | (
        cleaned["transaction_type"].eq("expense")
        & cleaned["category"].isin(EXPENSE_CATEGORIES)
    )
    valid_rows = (
        required_values_present
        & valid_amounts
        & cleaned["transaction_type"].isin(TRANSACTION_TYPES)
        & cleaned["transaction_status"].isin(TRANSACTION_STATUSES)
        & cleaned["category"].isin(CATEGORIES)
        & cleaned["currency"].str.fullmatch(r"[A-Z]{3}").fillna(False)
        & category_matches_type
    )

    invalid_row_count = int((~valid_rows).sum())
    cleaned = cleaned.loc[valid_rows].copy()
    cleaned["amount_cents"] = amounts.loc[valid_rows].astype("int64")
    for column, default_value in OPTIONAL_DEFAULTS.items():
        cleaned[column] = cleaned[column].fillna(default_value)

    duplicate_row_count = int(cleaned["transaction_id"].duplicated().sum())
    cleaned = cleaned.drop_duplicates(subset="transaction_id", keep="first")
    cleaned = cleaned.loc[:, TRANSACTION_COLUMNS].reset_index(drop=True)
    if filled_optional_values:
        _LOGGER.info(
            "Filled %d missing optional transaction fields with defaults",
            filled_optional_values,
        )
    if invalid_row_count:
        _LOGGER.warning("Dropped %d invalid transaction rows", invalid_row_count)
    if duplicate_row_count:
        _LOGGER.warning("Removed %d duplicate transaction rows", duplicate_row_count)
    validate_transactions(cleaned)
    return cleaned
