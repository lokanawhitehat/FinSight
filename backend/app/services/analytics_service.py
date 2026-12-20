from collections.abc import Mapping
from decimal import Decimal, ROUND_HALF_UP
from typing import Literal

import numpy as np
import pandas as pd

from app.utils.calculations import (
    calculate_net_cash_flow,
    calculate_percentage_change,
    calculate_savings_rate,
)
from app.utils.data_processing import clean_transactions
from app.utils.data_structures import aggregate_cents_by_key
from app.utils.validators import validate_budget_mapping

GrowthMetric = Literal["income", "expenses", "net_cash_flow"]
_CENT_STAT_QUANTUM = Decimal("0.01")
_MONTHLY_COLUMNS = (
    "month",
    "income_cents",
    "expenses_cents",
    "net_cash_flow_cents",
)


def _cleaned_and_completed(
    transactions: pd.DataFrame,
    user_id: str | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    cleaned = clean_transactions(transactions)
    if user_id is not None:
        if not isinstance(user_id, str) or not user_id.strip():
            raise ValueError("user_id must be a non-empty string when provided")
        cleaned = cleaned.loc[cleaned["user_id"].eq(user_id.strip())].copy()
    completed = cleaned.loc[cleaned["transaction_status"].eq("completed")]
    return cleaned, completed


def _sum_type(completed: pd.DataFrame, transaction_type: str) -> int:
    amounts = completed.loc[
        completed["transaction_type"].eq(transaction_type), "amount_cents"
    ]
    return int(amounts.sum())


def _monthly_amounts(
    completed: pd.DataFrame,
    transaction_type: str,
) -> pd.Series:
    selected = completed.loc[completed["transaction_type"].eq(transaction_type)]
    if selected.empty:
        return pd.Series(dtype="int64")
    months = selected["transaction_date"].dt.to_period("M")
    return selected.groupby(months)["amount_cents"].sum().astype("int64")


def _empty_monthly_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "month": pd.Series(dtype="string"),
            "income_cents": pd.Series(dtype="int64"),
            "expenses_cents": pd.Series(dtype="int64"),
            "net_cash_flow_cents": pd.Series(dtype="int64"),
        },
        columns=_MONTHLY_COLUMNS,
    )


def _to_cent_decimal(value: float | np.floating) -> Decimal:
    return Decimal(str(float(value))).quantize(
        _CENT_STAT_QUANTUM,
        rounding=ROUND_HALF_UP,
    )


def total_income(transactions: pd.DataFrame, *, user_id: str | None = None) -> int:
    _, completed = _cleaned_and_completed(transactions, user_id)
    return _sum_type(completed, "income")


def total_expenses(transactions: pd.DataFrame, *, user_id: str | None = None) -> int:
    _, completed = _cleaned_and_completed(transactions, user_id)
    return _sum_type(completed, "expense")


def net_cash_flow(transactions: pd.DataFrame, *, user_id: str | None = None) -> int:
    _, completed = _cleaned_and_completed(transactions, user_id)
    income_cents = _sum_type(completed, "income")
    expense_cents = _sum_type(completed, "expense")
    return calculate_net_cash_flow(income_cents, expense_cents)


def savings_rate(
    transactions: pd.DataFrame,
    *,
    user_id: str | None = None,
) -> Decimal | None:
    _, completed = _cleaned_and_completed(transactions, user_id)
    income_cents = _sum_type(completed, "income")
    expense_cents = _sum_type(completed, "expense")
    return calculate_savings_rate(income_cents, expense_cents)


def financial_summary(
    transactions: pd.DataFrame,
    *,
    user_id: str | None = None,
) -> dict[str, int | Decimal | None]:
    _, completed = _cleaned_and_completed(transactions, user_id)
    income_cents = _sum_type(completed, "income")
    expense_cents = _sum_type(completed, "expense")
    return {
        "total_income_cents": income_cents,
        "total_expenses_cents": expense_cents,
        "net_cash_flow_cents": calculate_net_cash_flow(income_cents, expense_cents),
        "savings_rate_percent": calculate_savings_rate(income_cents, expense_cents),
    }


def monthly_income_expenses(
    transactions: pd.DataFrame,
    *,
    user_id: str | None = None,
) -> pd.DataFrame:
    cleaned, completed = _cleaned_and_completed(transactions, user_id)
    if cleaned.empty:
        return _empty_monthly_frame()

    start_month = cleaned["transaction_date"].min().to_period("M")
    end_month = cleaned["transaction_date"].max().to_period("M")
    months = pd.period_range(start_month, end_month, freq="M")
    income = _monthly_amounts(completed, "income").reindex(months, fill_value=0)
    expenses = _monthly_amounts(completed, "expense").reindex(months, fill_value=0)
    income_values = income.to_numpy(dtype=np.int64)
    expense_values = expenses.to_numpy(dtype=np.int64)

    return pd.DataFrame(
        {
            "month": months.astype(str),
            "income_cents": income_values,
            "expenses_cents": expense_values,
            "net_cash_flow_cents": income_values - expense_values,
        },
        columns=_MONTHLY_COLUMNS,
    )


def category_expense_breakdown(
    transactions: pd.DataFrame,
    *,
    user_id: str | None = None,
) -> dict[str, int]:
    _, completed = _cleaned_and_completed(transactions, user_id)
    expenses = completed.loc[completed["transaction_type"].eq("expense")]
    grouped = aggregate_cents_by_key(
        zip(expenses["category"].tolist(), expenses["amount_cents"].tolist())
    )
    return dict(sorted(grouped.items(), key=lambda item: (-item[1], item[0])))


def average_daily_spending(
    transactions: pd.DataFrame,
    *,
    user_id: str | None = None,
) -> Decimal:
    cleaned, completed = _cleaned_and_completed(transactions, user_id)
    if cleaned.empty or completed.empty:
        return Decimal("0.00")

    first_day = completed["transaction_date"].min().normalize()
    last_day = completed["transaction_date"].max().normalize()
    calendar_days = pd.date_range(first_day, last_day, freq="D")
    expenses = completed.loc[completed["transaction_type"].eq("expense")]
    daily_totals = expenses.groupby(
        expenses["transaction_date"].dt.normalize()
    )["amount_cents"].sum()
    daily_values = daily_totals.reindex(calendar_days, fill_value=0).to_numpy(
        dtype=np.int64
    )
    return _to_cent_decimal(np.mean(daily_values))


def month_over_month_growth(
    transactions: pd.DataFrame,
    metric: GrowthMetric = "expenses",
    *,
    user_id: str | None = None,
) -> pd.DataFrame:
    value_columns = {
        "income": "income_cents",
        "expenses": "expenses_cents",
        "net_cash_flow": "net_cash_flow_cents",
    }
    if metric not in value_columns:
        raise ValueError(f"unsupported growth metric: {metric!r}")

    monthly = monthly_income_expenses(transactions, user_id=user_id)
    amount_column = value_columns[metric]
    amounts = monthly[amount_column].astype("int64").tolist()
    growth: list[Decimal | None] = [None]
    for previous, current in zip(amounts, amounts[1:]):
        growth.append(calculate_percentage_change(previous, current))

    if not amounts:
        growth = []
    return pd.DataFrame(
        {
            "month": monthly["month"].tolist(),
            "amount_cents": amounts,
            "growth_percent": pd.Series(growth, dtype="object"),
        }
    )


def top_spending_categories(
    transactions: pd.DataFrame,
    limit: int = 5,
    *,
    user_id: str | None = None,
) -> list[tuple[str, int]]:
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
        raise ValueError("limit must be a non-negative integer")
    if limit == 0:
        return []
    return list(category_expense_breakdown(transactions, user_id=user_id).items())[:limit]


def budget_utilization(
    transactions: pd.DataFrame,
    budgets: Mapping[str, int],
    *,
    user_id: str | None = None,
) -> dict[str, dict[str, int | Decimal | None]]:
    validated_budgets = validate_budget_mapping(budgets)
    spending = category_expense_breakdown(transactions, user_id=user_id)
    utilization: dict[str, dict[str, int | Decimal | None]] = {}
    for category, budget_cents in sorted(validated_budgets.items()):
        spent_cents = spending.get(category, 0)
        percentage = (
            None
            if budget_cents == 0
            else (
                Decimal(spent_cents)
                * 100
                / Decimal(budget_cents)
            ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        )
        utilization[category] = {
            "budget_cents": budget_cents,
            "spent_cents": spent_cents,
            "utilization_percent": percentage,
        }
    return utilization


def spending_trends(
    transactions: pd.DataFrame,
    *,
    user_id: str | None = None,
) -> dict[str, object]:
    monthly = monthly_income_expenses(transactions, user_id=user_id)
    expense_values = monthly["expenses_cents"].to_numpy(dtype=np.int64)
    if expense_values.size == 0:
        return {
            "monthly_expenses_cents": [],
            "average_monthly_expenses_cents": Decimal("0.00"),
            "median_monthly_expenses_cents": Decimal("0.00"),
            "standard_deviation_cents": Decimal("0.00"),
            "trend_slope_cents_per_month": Decimal("0.00"),
            "trend_direction": "insufficient_data",
        }

    slope = (
        float(np.polyfit(np.arange(expense_values.size), expense_values, 1)[0])
        if expense_values.size > 1
        else 0.0
    )
    direction = (
        "insufficient_data"
        if expense_values.size < 2
        else "increasing"
        if slope > 1
        else "decreasing"
        if slope < -1
        else "stable"
    )
    return {
        "monthly_expenses_cents": expense_values.astype(int).tolist(),
        "average_monthly_expenses_cents": _to_cent_decimal(np.mean(expense_values)),
        "median_monthly_expenses_cents": _to_cent_decimal(np.median(expense_values)),
        "standard_deviation_cents": _to_cent_decimal(np.std(expense_values, ddof=0)),
        "trend_slope_cents_per_month": _to_cent_decimal(slope),
        "trend_direction": direction,
    }
