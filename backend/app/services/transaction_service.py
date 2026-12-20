from collections.abc import Mapping
from datetime import date
from typing import Any
from uuid import uuid4

import pandas as pd
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import Transaction
from app.repositories import transaction_repository as repository
from app.services import analytics_service
from app.utils.data_processing import TRANSACTION_COLUMNS, clean_transactions


def _validate_transaction_values(values: Mapping[str, Any]) -> dict[str, Any]:
    transaction = dict(values)
    cleaned = clean_transactions(pd.DataFrame([transaction]))
    if cleaned.empty:
        raise ValueError("transaction contains invalid or missing required values")
    validated = cleaned.iloc[0].to_dict()
    if validated["amount_cents"] > 2_147_483_647:
        raise ValueError("amount_cents exceeds the supported database range")
    return validated


def _commit_write(db: Session) -> None:
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise


def create_transaction(
    db: Session,
    user_id: str,
    values: Mapping[str, Any],
) -> Transaction:
    if "user_id" in values:
        raise ValueError("user_id is assigned by the transaction service")
    values_with_id = dict(values)
    values_with_id.setdefault("transaction_id", f"txn-{uuid4().hex}")
    unknown_fields = set(values_with_id) - set(TRANSACTION_COLUMNS)
    if unknown_fields:
        raise ValueError(f"unsupported transaction fields: {', '.join(sorted(unknown_fields))}")
    validated = _validate_transaction_values(
        {**values_with_id, "user_id": user_id}
    )
    validated.pop("user_id")
    try:
        transaction = repository.create_transaction(db, user_id, validated)
        _commit_write(db)
        return transaction
    except SQLAlchemyError:
        db.rollback()
        raise


def get_transaction(
    db: Session,
    user_id: str,
    transaction_id: str,
) -> Transaction | None:
    return repository.get_transaction(db, user_id, transaction_id)


def list_transactions(
    db: Session,
    user_id: str,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
    category: str | None = None,
    transaction_type: str | None = None,
) -> list[Transaction]:
    return repository.list_transactions(
        db,
        user_id,
        start_date=start_date,
        end_date=end_date,
        category=category,
        transaction_type=transaction_type,
    )


def get_user_transactions_page(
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
    sort_order: str = "desc",
    page: int = 1,
    page_size: int = 25,
) -> tuple[list[Transaction], int]:
    if page < 1:
        raise ValueError("page must be at least one")
    if page_size < 1 or page_size > 100:
        raise ValueError("page_size must be between 1 and 100")
    filters = {
        "start_date": start_date,
        "end_date": end_date,
        "category": category,
        "transaction_type": transaction_type,
        "min_amount_cents": min_amount_cents,
        "max_amount_cents": max_amount_cents,
        "search": search,
    }
    total = repository.count_transactions(db, user_id, **filters)
    transactions = repository.list_transactions(
        db,
        user_id,
        **filters,
        sort_by=sort_by,
        sort_order=sort_order,
        offset=(page - 1) * page_size,
        limit=page_size,
    )
    return transactions, total


def update_transaction(
    db: Session,
    user_id: str,
    transaction_id: str,
    values: Mapping[str, Any],
) -> Transaction | None:
    allowed_update_fields = set(TRANSACTION_COLUMNS) - {
        "transaction_id",
        "user_id",
    }
    unknown_fields = set(values) - allowed_update_fields
    if unknown_fields:
        raise ValueError(f"unsupported transaction fields: {', '.join(sorted(unknown_fields))}")
    current = repository.get_transaction(db, user_id, transaction_id)
    if current is None:
        return None
    merged = {
        column.name: getattr(current, column.name)
        for column in current.__table__.columns
        if column.name in {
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
        }
    }
    merged.update(values)
    validated = _validate_transaction_values(merged)
    try:
        transaction = repository.update_transaction(
            db,
            user_id,
            transaction_id,
            {
                key: value
                for key, value in validated.items()
                if key not in {"transaction_id", "user_id"}
            },
        )
        _commit_write(db)
        return transaction
    except SQLAlchemyError:
        db.rollback()
        raise


def delete_transaction(db: Session, user_id: str, transaction_id: str) -> bool:
    try:
        deleted = repository.delete_transaction(db, user_id, transaction_id)
        if deleted:
            _commit_write(db)
        return deleted
    except SQLAlchemyError:
        db.rollback()
        raise


def get_user_analytics(
    db: Session,
    user_id: str,
) -> dict[str, object]:
    transactions = repository.transactions_dataframe(db, user_id)
    return analytics_service.financial_summary(transactions)


def get_user_monthly_analytics(
    db: Session,
    user_id: str,
) -> pd.DataFrame:
    transactions = repository.transactions_dataframe(db, user_id)
    return analytics_service.monthly_income_expenses(transactions)
