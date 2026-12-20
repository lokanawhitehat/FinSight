from collections.abc import Mapping
from datetime import date
from typing import Any

import pandas as pd
from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from app.models import Transaction
from app.utils.data_processing import TRANSACTION_COLUMNS

_CREATE_FIELDS = frozenset(TRANSACTION_COLUMNS) - {"user_id"}
_UPDATE_FIELDS = frozenset(TRANSACTION_COLUMNS) - {
    "transaction_id",
    "user_id",
}


def _transaction_query(
    user_id: str,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
    category: str | None = None,
    transaction_type: str | None = None,
    min_amount_cents: int | None = None,
    max_amount_cents: int | None = None,
    search: str | None = None,
) -> Select[tuple[Transaction]]:
    conditions = _transaction_conditions(
        user_id,
        start_date=start_date,
        end_date=end_date,
        category=category,
        transaction_type=transaction_type,
        min_amount_cents=min_amount_cents,
        max_amount_cents=max_amount_cents,
        search=search,
    )
    statement = select(Transaction).where(*conditions)
    return statement


def _transaction_conditions(
    user_id: str,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
    category: str | None = None,
    transaction_type: str | None = None,
    min_amount_cents: int | None = None,
    max_amount_cents: int | None = None,
    search: str | None = None,
):
    if not isinstance(user_id, str) or not user_id.strip():
        raise ValueError("user_id must be a non-empty string")
    if start_date is not None and end_date is not None and start_date > end_date:
        raise ValueError("start_date cannot be after end_date")
    if (
        min_amount_cents is not None
        and max_amount_cents is not None
        and min_amount_cents > max_amount_cents
    ):
        raise ValueError("min_amount_cents cannot exceed max_amount_cents")

    conditions = [Transaction.user_id == user_id.strip()]
    if start_date is not None:
        conditions.append(Transaction.transaction_date >= start_date)
    if end_date is not None:
        conditions.append(Transaction.transaction_date <= end_date)
    if category is not None:
        conditions.append(Transaction.category == category)
    if transaction_type is not None:
        conditions.append(Transaction.transaction_type == transaction_type)
    if min_amount_cents is not None:
        conditions.append(Transaction.amount_cents >= min_amount_cents)
    if max_amount_cents is not None:
        conditions.append(Transaction.amount_cents <= max_amount_cents)
    if search and search.strip():
        escaped = (
            search.strip()
            .replace("\\", "\\\\")
            .replace("%", "\\%")
            .replace("_", "\\_")
        )
        pattern = f"%{escaped}%"
        conditions.append(
            or_(
                Transaction.transaction_id.ilike(pattern, escape="\\"),
                Transaction.category.ilike(pattern, escape="\\"),
                Transaction.subcategory.ilike(pattern, escape="\\"),
                Transaction.description.ilike(pattern, escape="\\"),
                Transaction.payment_method.ilike(pattern, escape="\\"),
            )
        )
    return conditions


def get_transaction(
    db: Session,
    user_id: str,
    transaction_id: str,
) -> Transaction | None:
    if not isinstance(user_id, str) or not user_id.strip():
        raise ValueError("user_id must be a non-empty string")
    return db.scalar(
        select(Transaction).where(
            Transaction.user_id == user_id.strip(),
            Transaction.transaction_id == transaction_id,
        )
    )


def list_transactions(
    db: Session,
    user_id: str,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
    category: str | None = None,
    transaction_type: str | None = None,
    min_amount_cents: int | None = None,
    max_amount_cents: int | None = None,
    search: str | None = None,
    sort_by: str = "transaction_date",
    sort_order: str = "asc",
    offset: int = 0,
    limit: int | None = None,
) -> list[Transaction]:
    statement = _transaction_query(
        user_id,
        start_date=start_date,
        end_date=end_date,
        category=category,
        transaction_type=transaction_type,
        min_amount_cents=min_amount_cents,
        max_amount_cents=max_amount_cents,
        search=search,
    )
    sortable_columns = {
        "transaction_date": Transaction.transaction_date,
        "amount_cents": Transaction.amount_cents,
        "category": Transaction.category,
        "transaction_type": Transaction.transaction_type,
        "transaction_status": Transaction.transaction_status,
    }
    if sort_by not in sortable_columns:
        raise ValueError(f"unsupported sort field: {sort_by}")
    if sort_order not in {"asc", "desc"}:
        raise ValueError("sort_order must be asc or desc")
    if offset < 0 or (limit is not None and limit < 1):
        raise ValueError("pagination offset and limit must be positive")

    sort_column = sortable_columns[sort_by]
    ordered_column = sort_column.asc() if sort_order == "asc" else sort_column.desc()
    statement = statement.order_by(ordered_column, Transaction.transaction_id.asc())
    if limit is not None:
        statement = statement.limit(limit).offset(offset)
    return list(db.scalars(statement))


def count_transactions(
    db: Session,
    user_id: str,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
    category: str | None = None,
    transaction_type: str | None = None,
    min_amount_cents: int | None = None,
    max_amount_cents: int | None = None,
    search: str | None = None,
) -> int:
    conditions = _transaction_conditions(
        user_id,
        start_date=start_date,
        end_date=end_date,
        category=category,
        transaction_type=transaction_type,
        min_amount_cents=min_amount_cents,
        max_amount_cents=max_amount_cents,
        search=search,
    )
    return int(
        db.scalar(
            select(func.count()).select_from(Transaction).where(*conditions)
        )
        or 0
    )


def create_transaction(
    db: Session,
    user_id: str,
    values: Mapping[str, Any],
) -> Transaction:
    if not isinstance(user_id, str) or not user_id.strip():
        raise ValueError("user_id must be a non-empty string")
    unknown_fields = set(values) - _CREATE_FIELDS
    if unknown_fields:
        raise ValueError(f"unsupported transaction fields: {', '.join(sorted(unknown_fields))}")
    transaction = Transaction(user_id=user_id.strip(), **values)
    db.add(transaction)
    db.flush()
    return transaction


def update_transaction(
    db: Session,
    user_id: str,
    transaction_id: str,
    values: Mapping[str, Any],
) -> Transaction | None:
    unknown_fields = set(values) - _UPDATE_FIELDS
    if unknown_fields:
        raise ValueError(f"unsupported transaction fields: {', '.join(sorted(unknown_fields))}")
    transaction = get_transaction(db, user_id, transaction_id)
    if transaction is None:
        return None
    for field, value in values.items():
        setattr(transaction, field, value)
    db.flush()
    return transaction


def delete_transaction(db: Session, user_id: str, transaction_id: str) -> bool:
    transaction = get_transaction(db, user_id, transaction_id)
    if transaction is None:
        return False
    db.delete(transaction)
    db.flush()
    return True


def transactions_dataframe(
    db: Session,
    user_id: str,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
    category: str | None = None,
    transaction_type: str | None = None,
    min_amount_cents: int | None = None,
    max_amount_cents: int | None = None,
    search: str | None = None,
    sort_by: str = "transaction_date",
    sort_order: str = "asc",
) -> pd.DataFrame:
    transactions = list_transactions(
        db,
        user_id,
        start_date=start_date,
        end_date=end_date,
        category=category,
        transaction_type=transaction_type,
        min_amount_cents=min_amount_cents,
        max_amount_cents=max_amount_cents,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    rows = [
        {
            column: getattr(transaction, column)
            for column in TRANSACTION_COLUMNS
        }
        for transaction in transactions
    ]
    return pd.DataFrame(rows, columns=TRANSACTION_COLUMNS)
