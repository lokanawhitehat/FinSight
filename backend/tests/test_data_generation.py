from pathlib import Path

import pandas as pd
import pytest

from app.utils.data_generation import (
    DEFAULT_RANDOM_SEED,
    DEFAULT_TRANSACTION_COUNT,
    generate_synthetic_transactions,
)
from app.utils.data_processing import (
    EXPENSE_CATEGORIES,
    INCOME_CATEGORIES,
    TRANSACTION_COLUMNS,
    validate_transactions,
)


def test_generator_creates_reproducible_year_of_synthetic_transactions() -> None:
    first = generate_synthetic_transactions()
    second = generate_synthetic_transactions(
        DEFAULT_TRANSACTION_COUNT,
        DEFAULT_RANDOM_SEED,
    )

    pd.testing.assert_frame_equal(first, second)
    assert len(first) == DEFAULT_TRANSACTION_COUNT
    assert tuple(first.columns) == TRANSACTION_COLUMNS
    assert first["transaction_id"].is_unique
    assert first["amount_cents"].gt(0).all()
    assert first["amount_cents"].map(lambda amount: isinstance(amount, int)).all()
    assert first["currency"].eq("USD").all()
    assert set(first["transaction_type"]) == {"income", "expense"}
    assert set(first["transaction_status"]) == {"completed", "pending", "reversed"}
    assert set(first.loc[first["transaction_type"].eq("income"), "category"]) == set(
        INCOME_CATEGORIES
    )
    assert set(first.loc[first["transaction_type"].eq("expense"), "category"]) == set(
        EXPENSE_CATEGORIES
    )
    months = pd.to_datetime(first["transaction_date"]).dt.to_period("M")
    assert set(months) == set(pd.period_range("2025-01", "2025-12", freq="M"))
    validate_transactions(first)


def test_generator_rejects_too_small_dataset_and_non_integer_seed() -> None:
    with pytest.raises(ValueError, match="at least 1,000"):
        generate_synthetic_transactions(999)
    with pytest.raises(ValueError, match="at least 1,000"):
        generate_synthetic_transactions(1_000.5)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="seed must be an integer"):
        generate_synthetic_transactions(seed="seed")  # type: ignore[arg-type]


def test_saved_sample_matches_fixed_seed_generator() -> None:
    project_root = Path(__file__).resolve().parents[2]
    saved = pd.read_csv(project_root / "data/sample/transactions.csv")
    generated = generate_synthetic_transactions()
    pd.testing.assert_frame_equal(saved, generated)
