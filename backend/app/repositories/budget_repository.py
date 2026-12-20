from collections.abc import Mapping
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Budget

_WRITABLE_FIELDS = frozenset(("category", "amount_cents", "period_start"))


def get_budget(
    db: Session,
    user_id: str,
    budget_id: int,
) -> Budget | None:
    if not isinstance(user_id, str) or not user_id.strip():
        raise ValueError("user_id must be a non-empty string")
    return db.scalar(
        select(Budget).where(
            Budget.user_id == user_id.strip(),
            Budget.budget_id == budget_id,
        )
    )


def list_budgets(
    db: Session,
    user_id: str,
    *,
    period_start: date | None = None,
) -> list[Budget]:
    if not isinstance(user_id, str) or not user_id.strip():
        raise ValueError("user_id must be a non-empty string")
    statement = select(Budget).where(Budget.user_id == user_id.strip())
    if period_start is not None:
        statement = statement.where(Budget.period_start == period_start)
    return list(
        db.scalars(statement.order_by(Budget.period_start, Budget.category))
    )


def create_budget(
    db: Session,
    user_id: str,
    values: Mapping[str, Any],
) -> Budget:
    if not isinstance(user_id, str) or not user_id.strip():
        raise ValueError("user_id must be a non-empty string")
    unknown_fields = set(values) - _WRITABLE_FIELDS
    if unknown_fields:
        raise ValueError(f"unsupported budget fields: {', '.join(sorted(unknown_fields))}")
    budget = Budget(user_id=user_id.strip(), **values)
    db.add(budget)
    db.flush()
    return budget


def update_budget(
    db: Session,
    user_id: str,
    budget_id: int,
    values: Mapping[str, Any],
) -> Budget | None:
    unknown_fields = set(values) - _WRITABLE_FIELDS
    if unknown_fields:
        raise ValueError(f"unsupported budget fields: {', '.join(sorted(unknown_fields))}")
    budget = get_budget(db, user_id, budget_id)
    if budget is None:
        return None
    for field, value in values.items():
        setattr(budget, field, value)
    db.flush()
    return budget


def delete_budget(db: Session, user_id: str, budget_id: int) -> bool:
    budget = get_budget(db, user_id, budget_id)
    if budget is None:
        return False
    db.delete(budget)
    db.flush()
    return True
