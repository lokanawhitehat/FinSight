import pandas as pd
import pytest

from app.utils.data_processing import (
    TRANSACTION_COLUMNS,
    clean_transactions,
    find_duplicate_transaction_ids,
    validate_transactions,
)


def _row(
    transaction_id: str,
    *,
    transaction_date: str = "2025-01-01",
    transaction_type: str = "expense",
    category: str = "Groceries",
    amount_cents: object = 1_000,
) -> dict[str, object]:
    return {
        "transaction_id": transaction_id,
        "user_id": "user_001",
        "transaction_date": transaction_date,
        "transaction_type": transaction_type,
        "category": category,
        "subcategory": None,
        "description": " ",
        "amount_cents": amount_cents,
        "payment_method": None,
        "currency": "usd",
        "transaction_status": "COMPLETED",
    }


def test_cleaning_normalizes_and_fills_missing_optional_values() -> None:
    cleaned = clean_transactions(
        pd.DataFrame(
            [_row(" tx-1 ")],
            columns=TRANSACTION_COLUMNS,
        )
    )
    row = cleaned.iloc[0]
    assert row["transaction_id"] == "tx-1"
    assert row["transaction_date"] == pd.Timestamp("2025-01-01")
    assert row["transaction_type"] == "expense"
    assert row["category"] == "Groceries"
    assert row["amount_cents"] == 1_000
    assert row["currency"] == "USD"
    assert row["transaction_status"] == "completed"
    assert row["subcategory"] == "Unspecified"
    assert row["description"] == "No description"
    assert row["payment_method"] == "Unspecified"


def test_cleaning_drops_invalid_rows_and_duplicate_ids(
    caplog: pytest.LogCaptureFixture,
) -> None:
    rows = [
        _row("keep"),
        _row("keep", amount_cents=2_000),
        _row("bad-amount", amount_cents=-5),
        _row("bad-date", transaction_date="not-a-date"),
        _row("bad-type", transaction_type="transfer"),
        _row("bad-category", category="Pets"),
        _row("mismatched-category", transaction_type="income", category="Housing"),
        _row(" "),
    ]
    cleaned = clean_transactions(pd.DataFrame(rows, columns=TRANSACTION_COLUMNS))
    assert cleaned["transaction_id"].tolist() == ["keep"]
    assert cleaned["amount_cents"].tolist() == [1_000]
    assert "Dropped 6 invalid transaction rows" in caplog.text
    assert "Removed 1 duplicate transaction rows" in caplog.text


def test_duplicate_detection_uses_trimmed_transaction_ids() -> None:
    transactions = pd.DataFrame(
        {"transaction_id": ["tx-1", " tx-1 ", "tx-2", None]}
    )
    assert find_duplicate_transaction_ids(transactions) == {"tx-1"}
    with pytest.raises(ValueError, match="transaction_id column"):
        find_duplicate_transaction_ids(pd.DataFrame({"id": [1]}))


def test_validation_rejects_bad_schema_and_invalid_rows() -> None:
    with pytest.raises(ValueError, match="missing required transaction columns"):
        clean_transactions(pd.DataFrame({"id": [1]}))

    invalid = pd.DataFrame(
        [_row("bad", transaction_type="income", category="Housing")],
        columns=TRANSACTION_COLUMNS,
    )
    with pytest.raises(
        ValueError,
        match="income transactions must use an income category",
    ):
        validate_transactions(invalid)


def test_cleaning_fills_optional_columns_that_are_absent() -> None:
    row = _row("tx-1")
    for column in ("subcategory", "description", "payment_method"):
        row.pop(column)
    cleaned = clean_transactions(pd.DataFrame([row]))
    assert cleaned.loc[0, "subcategory"] == "Unspecified"
    assert cleaned.loc[0, "description"] == "No description"
    assert cleaned.loc[0, "payment_method"] == "Unspecified"
