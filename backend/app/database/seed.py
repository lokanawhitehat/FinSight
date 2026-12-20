from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import func, insert, select
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.database.connection import get_session_factory
from app.models import Transaction, User
from app.utils.data_processing import clean_transactions

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DATASET_PATH = PROJECT_ROOT / "data" / "sample" / "transactions.csv"


def _insert_on_conflict_do_nothing(
    db: Session,
    model: type[User] | type[Transaction],
    rows: list[dict[str, Any]],
    conflict_column: str,
) -> int:
    if not rows:
        return 0

    dialect = db.get_bind().dialect.name
    if dialect == "postgresql":
        statement = postgresql_insert(model)
    elif dialect == "sqlite":
        statement = sqlite_insert(model)
    else:
        existing_ids = set(
            db.scalars(
                select(getattr(model, conflict_column)).where(
                    getattr(model, conflict_column).in_(
                        [row[conflict_column] for row in rows]
                    )
                )
            )
        )
        new_rows = [
            row for row in rows if row[conflict_column] not in existing_ids
        ]
        if not new_rows:
            return 0
        result = db.execute(insert(model), new_rows)
        return result.rowcount or 0

    inserted_count = 0
    batch_size = 80
    for offset in range(0, len(rows), batch_size):
        batch = rows[offset : offset + batch_size]
        result = db.execute(
            statement.values(batch).on_conflict_do_nothing(
                index_elements=[conflict_column]
            ).returning(getattr(model, conflict_column))
        )
        inserted_count += len(result.scalars().all())
    return inserted_count


def seed_transactions(
    db: Session,
    dataset_path: str | Path = DEFAULT_DATASET_PATH,
) -> dict[str, int]:
    path = Path(dataset_path)
    raw_transactions = pd.read_csv(path)
    transactions = clean_transactions(raw_transactions)
    if transactions.empty:
        raise ValueError(f"dataset contains no valid transactions: {path}")

    user_ids = sorted(transactions["user_id"].unique().tolist())
    users_inserted = _insert_on_conflict_do_nothing(
        db,
        User,
        [{"user_id": user_id} for user_id in user_ids],
        "user_id",
    )
    transaction_rows: list[dict[str, Any]] = []
    for row in transactions.to_dict(orient="records"):
        row["transaction_date"] = pd.Timestamp(row["transaction_date"]).date()
        transaction_rows.append(row)
    transactions_inserted = _insert_on_conflict_do_nothing(
        db,
        Transaction,
        transaction_rows,
        "transaction_id",
    )
    db.commit()
    total_records = db.scalar(select(func.count()).select_from(Transaction)) or 0
    return {
        "users_inserted": users_inserted,
        "transactions_inserted": transactions_inserted,
        "transactions_total": total_records,
    }


def main() -> None:
    session = get_session_factory()()
    try:
        result = seed_transactions(session)
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
    print(
        "Seed complete: "
        f"{result['transactions_inserted']} transactions inserted; "
        f"{result['transactions_total']} total transactions; "
        f"{result['users_inserted']} users inserted."
    )


if __name__ == "__main__":
    main()
