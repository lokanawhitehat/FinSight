from collections.abc import Mapping
from calendar import monthrange
from datetime import date
from decimal import Decimal
from numbers import Integral
from typing import Any

import pandas as pd
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.repositories import transaction_repository
from app.models import Budget
from app.repositories import budget_repository as repository
from app.services import analytics_service
from app.utils.validators import validate_budget_mapping


_BUDGET_FIELDS = frozenset(("category", "amount_cents", "period_start"))


def _validate_budget_values(
    values: Mapping[str, Any],
    *,
    require_all: bool = False,
) -> dict[str, Any]:
    validated = dict(values)
    unknown_fields = set(validated) - _BUDGET_FIELDS
    if unknown_fields:
        raise ValueError(f"unsupported budget fields: {', '.join(sorted(unknown_fields))}")
    missing_fields = _BUDGET_FIELDS - set(validated)
    if require_all and missing_fields:
        raise ValueError(f"missing budget fields: {', '.join(sorted(missing_fields))}")

    category = validated.get("category")
    if category is not None:
        if not isinstance(category, str):
            raise ValueError("budget category must be a string")
        amount = validated.get("amount_cents", 0)
        canonical = validate_budget_mapping({category: amount})
        validated["category"] = next(iter(canonical))
        if "amount_cents" in validated:
            validated["amount_cents"] = canonical[validated["category"]]
            if validated["amount_cents"] > 2_147_483_647:
                raise ValueError("budget amount exceeds the supported database range")
    elif "amount_cents" in validated:
        amount = validated["amount_cents"]
        if (
            isinstance(amount, bool)
            or not isinstance(amount, Integral)
            or amount < 0
        ):
            raise ValueError("budget amount must be non-negative integer cents")
        if amount > 2_147_483_647:
            raise ValueError("budget amount exceeds the supported database range")
        validated["amount_cents"] = int(amount)

    period_start = validated.get("period_start")
    if isinstance(period_start, str):
        try:
            period_start = date.fromisoformat(period_start)
        except ValueError as error:
            raise ValueError("period_start must be an ISO calendar date") from error
        validated["period_start"] = period_start
    if period_start is not None and (
        not isinstance(period_start, date) or period_start.day != 1
    ):
        raise ValueError("period_start must be the first day of a month")
    return validated


def _commit_write(db: Session) -> None:
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise


def create_budget(
    db: Session,
    user_id: str,
    values: Mapping[str, Any],
) -> Budget:
    validated = _validate_budget_values(values, require_all=True)
    try:
        budget = repository.create_budget(db, user_id, validated)
        _commit_write(db)
        return budget
    except SQLAlchemyError:
        db.rollback()
        raise


def get_budget(db: Session, user_id: str, budget_id: int) -> Budget | None:
    return repository.get_budget(db, user_id, budget_id)


def list_budgets(
    db: Session,
    user_id: str,
    *,
    period_start: date | None = None,
) -> list[Budget]:
    return repository.list_budgets(db, user_id, period_start=period_start)


def get_budget_utilization(
    db: Session,
    user_id: str,
    period_start: date,
) -> dict[str, dict[str, int | Decimal | None]]:
    if not isinstance(period_start, date) or period_start.day != 1:
        raise ValueError("period_start must be the first day of a month")
    budgets = repository.list_budgets(
        db,
        user_id,
        period_start=period_start,
    )
    budget_amounts = {
        budget.category: budget.amount_cents
        for budget in budgets
    }
    last_day = date(
        period_start.year,
        period_start.month,
        monthrange(period_start.year, period_start.month)[1],
    )
    transactions = transaction_repository.transactions_dataframe(
        db,
        user_id,
        start_date=period_start,
        end_date=last_day,
    )
    return analytics_service.budget_utilization(transactions, budget_amounts)


def update_budget(
    db: Session,
    user_id: str,
    budget_id: int,
    values: Mapping[str, Any],
) -> Budget | None:
    current = repository.get_budget(db, user_id, budget_id)
    if current is None:
        return None
    merged = {
        "category": current.category,
        "amount_cents": current.amount_cents,
        "period_start": current.period_start,
    }
    merged.update(values)
    validated = _validate_budget_values(merged)
    try:
        budget = repository.update_budget(db, user_id, budget_id, validated)
        _commit_write(db)
        return budget
    except SQLAlchemyError:
        db.rollback()
        raise


def delete_budget(db: Session, user_id: str, budget_id: int) -> bool:
    try:
        deleted = repository.delete_budget(db, user_id, budget_id)
        if deleted:
            _commit_write(db)
        return deleted
    except SQLAlchemyError:
        db.rollback()
        raise
