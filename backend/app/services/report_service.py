from datetime import UTC, date, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Literal

import pandas as pd
from sqlalchemy.orm import Session

from app.repositories.transaction_repository import transactions_dataframe
from app.core.exceptions import APIException
from app.services import analytics_service
from app.utils.data_processing import clean_transactions

_AVERAGE_QUANTUM = Decimal("0.01")
ReportMetric = Literal["income", "expenses", "net_cash_flow"]
TransactionTypeFilter = Literal["income", "expense"]


def _load_transactions(
    db: Session,
    user_id: str,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
    transaction_type: TransactionTypeFilter | None = None,
    category: str | None = None,
) -> pd.DataFrame:
    transactions = transactions_dataframe(
        db,
        user_id,
        start_date=start_date,
        end_date=end_date,
        transaction_type=transaction_type,
        category=category,
    )
    return clean_transactions(transactions)


def _currency(transactions: pd.DataFrame) -> str:
    if transactions.empty:
        return "USD"
    currencies = transactions["currency"].unique()
    if len(currencies) != 1:
        raise APIException(
            status_code=422,
            code="multiple_currencies",
            message="Analytics require transactions in one currency per result.",
        )
    return str(currencies[0])


def currency_for_period(
    db: Session,
    user_id: str,
    start_date: date,
    end_date: date,
) -> str:
    transactions = _load_transactions(
        db,
        user_id,
        start_date=start_date,
        end_date=end_date,
    )
    if transactions.empty:
        transactions = _load_transactions(db, user_id)
    return _currency(transactions)


def _average_monthly_cents(monthly: pd.DataFrame, column: str) -> Decimal:
    if monthly.empty:
        return Decimal("0.00")
    total = sum(int(value) for value in monthly[column])
    return (Decimal(total) / Decimal(len(monthly))).quantize(
        _AVERAGE_QUANTUM,
        rounding=ROUND_HALF_UP,
    )


def financial_summary(
    db: Session,
    user_id: str,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
    transaction_type: TransactionTypeFilter | None = None,
    category: str | None = None,
) -> dict[str, object]:
    transactions = _load_transactions(
        db,
        user_id,
        start_date=start_date,
        end_date=end_date,
        transaction_type=transaction_type,
        category=category,
    )
    amounts = analytics_service.financial_summary(transactions)
    monthly = analytics_service.monthly_income_expenses(transactions)
    categories = analytics_service.category_expense_breakdown(transactions)

    start = transactions["transaction_date"].min().date() if not transactions.empty else None
    end = transactions["transaction_date"].max().date() if not transactions.empty else None
    return {
        "currency": _currency(transactions),
        "total_income_cents": amounts["total_income_cents"],
        "total_expenses_cents": amounts["total_expenses_cents"],
        "net_savings_cents": amounts["net_cash_flow_cents"],
        "savings_rate_percent": amounts["savings_rate_percent"],
        "average_monthly_income_cents": _average_monthly_cents(
            monthly,
            "income_cents",
        ),
        "average_monthly_expenses_cents": _average_monthly_cents(
            monthly,
            "expenses_cents",
        ),
        "transaction_count": len(transactions),
        "highest_spending_category": next(iter(categories), None),
        "period_start": start,
        "period_end": end,
    }


def category_breakdown(
    db: Session,
    user_id: str,
    transaction_type: Literal["income", "expense"],
    *,
    start_date: date | None = None,
    end_date: date | None = None,
    filter_transaction_type: TransactionTypeFilter | None = None,
    category: str | None = None,
) -> dict[str, object]:
    transactions = _load_transactions(
        db,
        user_id,
        start_date=start_date,
        end_date=end_date,
        transaction_type=filter_transaction_type,
        category=category,
    )
    completed = transactions.loc[
        transactions["transaction_status"].eq("completed")
        & transactions["transaction_type"].eq(transaction_type)
    ]

    if transaction_type == "expense":
        amounts = analytics_service.category_expense_breakdown(transactions)
    elif completed.empty:
        amounts = {}
    else:
        grouped = completed.groupby("category")["amount_cents"].sum()
        amounts = {
            str(category): int(value)
            for category, value in grouped.items()
        }

    total_cents = sum(amounts.values())
    items = [
        {
            "category": category,
            "amount_cents": amount_cents,
            "share_percent": (
                None
                if total_cents == 0
                else (Decimal(amount_cents) * 100 / Decimal(total_cents)).quantize(
                    _AVERAGE_QUANTUM,
                    rounding=ROUND_HALF_UP,
                )
            ),
        }
        for category, amount_cents in sorted(
            amounts.items(),
            key=lambda item: (-item[1], item[0]),
        )
    ]
    return {
        "currency": _currency(transactions),
        "transaction_type": transaction_type,
        "total_cents": total_cents,
        "items": items,
    }


def monthly_trends(
    db: Session,
    user_id: str,
    metric: ReportMetric = "expenses",
    *,
    start_date: date | None = None,
    end_date: date | None = None,
    transaction_type: TransactionTypeFilter | None = None,
    category: str | None = None,
) -> dict[str, object]:
    transactions = _load_transactions(
        db,
        user_id,
        start_date=start_date,
        end_date=end_date,
        transaction_type=transaction_type,
        category=category,
    )
    monthly = analytics_service.monthly_income_expenses(transactions)
    growth = analytics_service.month_over_month_growth(
        transactions,
        metric=metric,
    )
    growth_by_month = dict(zip(growth["month"], growth["growth_percent"]))
    items = [
        {
            **row,
            "growth_percent": growth_by_month.get(row["month"]),
        }
        for row in monthly.to_dict(orient="records")
    ]
    return {
        "currency": _currency(transactions),
        "metric": metric,
        "items": items,
    }


def cash_flow_analysis(
    db: Session,
    user_id: str,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
    transaction_type: TransactionTypeFilter | None = None,
    category: str | None = None,
) -> dict[str, object]:
    transactions = _load_transactions(
        db,
        user_id,
        start_date=start_date,
        end_date=end_date,
        transaction_type=transaction_type,
        category=category,
    )
    monthly = analytics_service.monthly_income_expenses(transactions)
    cumulative = 0
    items: list[dict[str, int | str]] = []
    for row in monthly.to_dict(orient="records"):
        cash_flow = int(row["net_cash_flow_cents"])
        cumulative += cash_flow
        items.append(
            {
                **row,
                "cumulative_net_cash_flow_cents": cumulative,
            }
        )
    summary = analytics_service.financial_summary(transactions)
    return {
        "currency": _currency(transactions),
        "net_cash_flow_cents": summary["net_cash_flow_cents"],
        "items": items,
    }


def savings_analysis(
    db: Session,
    user_id: str,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
    transaction_type: TransactionTypeFilter | None = None,
    category: str | None = None,
) -> dict[str, object]:
    transactions = _load_transactions(
        db,
        user_id,
        start_date=start_date,
        end_date=end_date,
        transaction_type=transaction_type,
        category=category,
    )
    amounts = analytics_service.financial_summary(transactions)
    monthly = analytics_service.monthly_income_expenses(transactions)
    items: list[dict[str, int | str | Decimal | None]] = []
    for row in monthly.to_dict(orient="records"):
        income_cents = int(row["income_cents"])
        expense_cents = int(row["expenses_cents"])
        items.append(
            {
                "month": row["month"],
                "income_cents": income_cents,
                "expenses_cents": expense_cents,
                "savings_cents": int(row["net_cash_flow_cents"]),
                "savings_rate_percent": analytics_service.calculate_savings_rate(
                    income_cents,
                    expense_cents,
                ),
            }
        )
    return {
        "currency": _currency(transactions),
        "total_savings_cents": amounts["net_cash_flow_cents"],
        "savings_rate_percent": amounts["savings_rate_percent"],
        "items": items,
    }


def financial_report_summary(
    db: Session,
    user_id: str,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
    transaction_type: TransactionTypeFilter | None = None,
    category: str | None = None,
) -> dict[str, object]:
    summary = financial_summary(
        db,
        user_id,
        start_date=start_date,
        end_date=end_date,
        transaction_type=transaction_type,
        category=category,
    )
    summary["generated_at"] = datetime.now(UTC)
    return summary
