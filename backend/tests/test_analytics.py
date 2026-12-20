from decimal import Decimal

import pandas as pd
import pytest

from app.services.analytics_service import (
    average_daily_spending,
    budget_utilization,
    category_expense_breakdown,
    financial_summary,
    month_over_month_growth,
    monthly_income_expenses,
    net_cash_flow,
    savings_rate,
    spending_trends,
    top_spending_categories,
    total_expenses,
    total_income,
)
from app.utils.data_processing import TRANSACTION_COLUMNS


def _transaction(
    transaction_id: str,
    transaction_date: str,
    transaction_type: str,
    category: str,
    amount_cents: int,
    status: str = "completed",
    user_id: str = "user_001",
) -> dict[str, object]:
    return {
        "transaction_id": transaction_id,
        "user_id": user_id,
        "transaction_date": transaction_date,
        "transaction_type": transaction_type,
        "category": category,
        "subcategory": "Test",
        "description": "Synthetic test transaction",
        "amount_cents": amount_cents,
        "payment_method": "Debit Card",
        "currency": "USD",
        "transaction_status": status,
    }


@pytest.fixture
def transactions() -> pd.DataFrame:
    rows = [
        _transaction("tx-1", "2025-01-01", "income", "Salary", 100_000),
        _transaction("tx-2", "2025-01-01", "expense", "Groceries", 10_000),
        _transaction("tx-3", "2025-01-02", "expense", "Housing", 20_000),
        _transaction("tx-4", "2025-01-15", "income", "Freelance Income", 50_000, "pending"),
        _transaction("tx-5", "2025-01-15", "expense", "Dining", 5_000, "pending"),
        _transaction("tx-6", "2025-02-01", "expense", "Groceries", 10_000),
        _transaction("tx-7", "2025-02-01", "income", "Salary", 120_000),
        _transaction("tx-8", "2025-02-02", "expense", "Housing", 30_000, "reversed"),
    ]
    return pd.DataFrame(rows, columns=TRANSACTION_COLUMNS)


def test_financial_totals_use_completed_transactions(transactions: pd.DataFrame) -> None:
    assert total_income(transactions) == 220_000
    assert total_expenses(transactions) == 40_000
    assert net_cash_flow(transactions) == 180_000
    assert savings_rate(transactions) == Decimal("81.82")
    assert financial_summary(transactions) == {
        "total_income_cents": 220_000,
        "total_expenses_cents": 40_000,
        "net_cash_flow_cents": 180_000,
        "savings_rate_percent": Decimal("81.82"),
    }


def test_monthly_income_expenses_and_growth(transactions: pd.DataFrame) -> None:
    monthly = monthly_income_expenses(transactions)
    assert monthly.to_dict("records") == [
        {
            "month": "2025-01",
            "income_cents": 100_000,
            "expenses_cents": 30_000,
            "net_cash_flow_cents": 70_000,
        },
        {
            "month": "2025-02",
            "income_cents": 120_000,
            "expenses_cents": 10_000,
            "net_cash_flow_cents": 110_000,
        },
    ]
    growth = month_over_month_growth(transactions)
    assert growth["growth_percent"].tolist() == [None, Decimal("-66.67")]
    income_growth = month_over_month_growth(transactions, metric="income")
    assert income_growth["growth_percent"].tolist() == [None, Decimal("20.00")]
    with pytest.raises(ValueError, match="unsupported growth metric"):
        month_over_month_growth(transactions, metric="savings")


def test_category_spending_and_top_categories(transactions: pd.DataFrame) -> None:
    expected = {"Groceries": 20_000, "Housing": 20_000}
    assert category_expense_breakdown(transactions) == expected
    assert top_spending_categories(transactions) == [
        ("Groceries", 20_000),
        ("Housing", 20_000),
    ]
    assert top_spending_categories(transactions, limit=1) == [("Groceries", 20_000)]
    assert top_spending_categories(transactions, limit=0) == []
    with pytest.raises(ValueError, match="non-negative integer"):
        top_spending_categories(transactions, limit=-1)


def test_average_daily_spending_uses_inclusive_calendar_range(
    transactions: pd.DataFrame,
) -> None:
    assert average_daily_spending(transactions) == Decimal("1250.00")


def test_budget_utilization_handles_zero_and_unspent_budgets(
    transactions: pd.DataFrame,
) -> None:
    assert budget_utilization(
        transactions,
        {"Groceries": 25_000, "Housing": 20_000, "Dining": 0},
    ) == {
        "Dining": {
            "budget_cents": 0,
            "spent_cents": 0,
            "utilization_percent": None,
        },
        "Groceries": {
            "budget_cents": 25_000,
            "spent_cents": 20_000,
            "utilization_percent": Decimal("80.00"),
        },
        "Housing": {
            "budget_cents": 20_000,
            "spent_cents": 20_000,
            "utilization_percent": Decimal("100.00"),
        },
    }

    with pytest.raises(ValueError, match="cannot be negative"):
        budget_utilization(transactions, {"Groceries": -1})
    with pytest.raises(ValueError, match="integer cents"):
        budget_utilization(transactions, {"Groceries": 10.5})
    with pytest.raises(ValueError, match="unsupported expense category"):
        budget_utilization(transactions, {"Salary": 10_000})


def test_spending_trends_include_numpy_statistics(transactions: pd.DataFrame) -> None:
    trends = spending_trends(transactions)
    assert trends["monthly_expenses_cents"] == [30_000, 10_000]
    assert trends["average_monthly_expenses_cents"] == Decimal("20000.00")
    assert trends["median_monthly_expenses_cents"] == Decimal("20000.00")
    assert trends["standard_deviation_cents"] == Decimal("10000.00")
    assert trends["trend_slope_cents_per_month"] == Decimal("-20000.00")
    assert trends["trend_direction"] == "decreasing"


def test_empty_and_zero_income_inputs_are_safe() -> None:
    empty = pd.DataFrame()
    assert total_income(empty) == 0
    assert total_expenses(empty) == 0
    assert net_cash_flow(empty) == 0
    assert savings_rate(empty) is None
    assert average_daily_spending(empty) == Decimal("0.00")
    assert monthly_income_expenses(empty).empty
    assert month_over_month_growth(empty).empty
    assert category_expense_breakdown(empty) == {}
    assert top_spending_categories(empty) == []
    assert spending_trends(empty)["trend_direction"] == "insufficient_data"

    expenses_only = pd.DataFrame(
        [_transaction("expense-1", "2025-01-01", "expense", "Groceries", 100)],
        columns=TRANSACTION_COLUMNS,
    )
    assert savings_rate(expenses_only) is None
    assert financial_summary(expenses_only)["net_cash_flow_cents"] == -100


def test_analytics_can_scope_results_to_one_user(transactions: pd.DataFrame) -> None:
    another_user = _transaction(
        "other-user",
        "2025-03-01",
        "income",
        "Salary",
        90_000,
        user_id="user_002",
    )
    combined = pd.concat(
        [transactions, pd.DataFrame([another_user], columns=TRANSACTION_COLUMNS)],
        ignore_index=True,
    )
    assert total_income(combined) == 310_000
    assert total_income(combined, user_id="user_001") == 220_000
    assert total_income(combined, user_id="user_002") == 90_000
    assert monthly_income_expenses(combined, user_id="user_002")["month"].tolist() == [
        "2025-03"
    ]
    with pytest.raises(ValueError, match="non-empty string"):
        total_income(combined, user_id=" ")


def test_analytics_rejects_mixed_currency_totals(transactions: pd.DataFrame) -> None:
    transactions.loc[1, "currency"] = "EUR"
    with pytest.raises(ValueError, match="single currency"):
        total_expenses(transactions)
