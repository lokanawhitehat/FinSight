from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.seed import seed_transactions
from app.models import Budget, Transaction
from app.repositories import user_repository
from app.services import budget_service, transaction_service


def _transaction_values(
    transaction_id: str = "tx-001",
    *,
    transaction_date: str = "2025-03-15",
    category: str = "Groceries",
    amount_cents: int = 4_250,
) -> dict[str, object]:
    return {
        "transaction_id": transaction_id,
        "transaction_date": transaction_date,
        "transaction_type": "expense",
        "category": category,
        "subcategory": "Supermarket",
        "description": "Synthetic grocery purchase",
        "amount_cents": amount_cents,
        "payment_method": "Debit Card",
        "currency": "USD",
        "transaction_status": "completed",
    }


def _create_user(db: Session, user_id: str) -> None:
    user_repository.create_user(db, user_id)
    db.commit()


def test_transaction_crud_filters_and_user_isolation(
    database_session: Session,
) -> None:
    _create_user(database_session, "user_a")
    _create_user(database_session, "user_b")

    created = transaction_service.create_transaction(
        database_session,
        "user_a",
        _transaction_values(),
    )
    assert created.user_id == "user_a"
    assert transaction_service.get_transaction(
        database_session,
        "user_b",
        "tx-001",
    ) is None
    assert transaction_service.list_transactions(database_session, "user_b") == []
    assert len(
        transaction_service.list_transactions(
            database_session,
            "user_a",
            start_date=date(2025, 3, 1),
            end_date=date(2025, 3, 31),
            category="Groceries",
            transaction_type="expense",
        )
    ) == 1
    assert transaction_service.list_transactions(
        database_session,
        "user_a",
        category="Housing",
    ) == []

    updated = transaction_service.update_transaction(
        database_session,
        "user_a",
        "tx-001",
        {"amount_cents": 5_000},
    )
    assert updated is not None
    assert updated.amount_cents == 5_000
    assert transaction_service.update_transaction(
        database_session,
        "user_b",
        "tx-001",
        {"amount_cents": 1},
    ) is None
    assert transaction_service.delete_transaction(
        database_session,
        "user_b",
        "tx-001",
    ) is False
    assert transaction_service.delete_transaction(
        database_session,
        "user_a",
        "tx-001",
    )
    assert transaction_service.get_transaction(
        database_session,
        "user_a",
        "tx-001",
    ) is None


def test_transaction_input_validation_and_database_constraints(
    database_session: Session,
) -> None:
    _create_user(database_session, "user_a")

    with pytest.raises(ValueError, match="user_id is assigned"):
        transaction_service.create_transaction(
            database_session,
            "user_a",
            {**_transaction_values(), "user_id": "user_b"},
        )
    with pytest.raises(ValueError, match="invalid or missing required"):
        transaction_service.create_transaction(
            database_session,
            "user_a",
            _transaction_values(amount_cents=-5),
        )
    with pytest.raises(ValueError, match="unsupported transaction fields"):
        transaction_service.update_transaction(
            database_session,
            "user_a",
            "tx-unknown",
            {"user_id": "user_b"},
        )

    database_session.add(
        Transaction(
            transaction_id="tx-invalid",
            user_id="user_a",
            transaction_date=date(2025, 3, 15),
            transaction_type="expense",
            category="Groceries",
            subcategory="Supermarket",
            description="Invalid zero-amount transaction",
            amount_cents=0,
            payment_method="Debit Card",
            currency="USD",
            transaction_status="completed",
        )
    )
    with pytest.raises(IntegrityError):
        database_session.flush()
    database_session.rollback()


def test_duplicate_transaction_failure_rolls_back_without_partial_write(
        database_session: Session,
) -> None:
        _create_user(database_session, "user_a")
        transaction_service.create_transaction(
            database_session,
            "user_a",
            _transaction_values(),
        )

        with pytest.raises(IntegrityError):
            transaction_service.create_transaction(
                database_session,
                "user_a",
                _transaction_values(amount_cents=8_500),
            )

        assert database_session.scalar(
            select(func.count()).select_from(Transaction)
        ) == 1
        transaction_service.create_transaction(
            database_session,
            "user_a",
            _transaction_values("tx-after-rollback"),
        )
        assert database_session.scalar(
            select(func.count()).select_from(Transaction)
        ) == 2


def test_budget_crud_is_user_scoped_and_rejects_duplicate_periods(
    database_session: Session,
) -> None:
    _create_user(database_session, "user_a")
    _create_user(database_session, "user_b")
    budget = budget_service.create_budget(
        database_session,
        "user_a",
        {
            "category": "Groceries",
            "amount_cents": 45_000,
            "period_start": "2025-03-01",
        },
    )
    assert budget.period_start == date(2025, 3, 1)
    assert budget_service.get_budget(database_session, "user_b", budget.budget_id) is None
    assert budget_service.list_budgets(
        database_session,
        "user_a",
        period_start=date(2025, 3, 1),
    ) == [budget]
    updated = budget_service.update_budget(
        database_session,
        "user_a",
        budget.budget_id,
        {"amount_cents": 48_000},
    )
    assert updated is not None
    assert updated.amount_cents == 48_000
    assert budget_service.update_budget(
        database_session,
        "user_b",
        budget.budget_id,
        {"amount_cents": 1},
    ) is None
    with pytest.raises(IntegrityError):
        budget_service.create_budget(
            database_session,
            "user_a",
            {
                "category": "Groceries",
                "amount_cents": 50_000,
                "period_start": "2025-03-01",
            },
        )
    with pytest.raises(ValueError, match="first day of a month"):
        budget_service.create_budget(
            database_session,
            "user_a",
            {
                "category": "Groceries",
                "amount_cents": 50_000,
                "period_start": "2025-03-02",
            },
        )

    assert budget_service.delete_budget(
        database_session,
        "user_b",
        budget.budget_id,
    ) is False
    assert budget_service.delete_budget(
        database_session,
        "user_a",
        budget.budget_id,
    )
    assert budget_service.get_budget(
        database_session,
        "user_a",
        budget.budget_id,
    ) is None


def test_database_sourced_analytics_are_scoped_to_user(
    database_session: Session,
) -> None:
    _create_user(database_session, "user_a")
    _create_user(database_session, "user_b")
    transaction_service.create_transaction(
        database_session,
        "user_a",
        {
            **_transaction_values(category="Salary", amount_cents=125_000),
            "transaction_type": "income",
        },
    )
    transaction_service.create_transaction(
        database_session,
        "user_a",
        _transaction_values("tx-expense", amount_cents=25_000),
    )
    transaction_service.create_transaction(
        database_session,
        "user_b",
        {
            **_transaction_values("tx-other", category="Salary", amount_cents=900_000),
            "transaction_type": "income",
        },
    )

    summary = transaction_service.get_user_analytics(database_session, "user_a")
    assert summary == {
        "total_income_cents": 125_000,
        "total_expenses_cents": 25_000,
        "net_cash_flow_cents": 100_000,
        "savings_rate_percent": Decimal("80.00"),
    }
    monthly = transaction_service.get_user_monthly_analytics(
        database_session,
        "user_a",
    )
    assert monthly["month"].tolist() == ["2025-03"]
    assert monthly.loc[0, "net_cash_flow_cents"] == 100_000


def test_persisted_budget_utilization_uses_user_and_month_scope(
    database_session: Session,
) -> None:
    _create_user(database_session, "user_a")
    _create_user(database_session, "user_b")
    transaction_service.create_transaction(
        database_session,
        "user_a",
        _transaction_values(amount_cents=25_000),
    )
    transaction_service.create_transaction(
        database_session,
        "user_a",
        _transaction_values(
            "tx-next-month",
            transaction_date="2025-04-01",
            amount_cents=10_000,
        ),
    )
    transaction_service.create_transaction(
        database_session,
        "user_b",
        _transaction_values("tx-user-b", amount_cents=900_000),
    )
    budget_service.create_budget(
        database_session,
        "user_a",
        {
            "category": "Groceries",
            "amount_cents": 30_000,
            "period_start": "2025-03-01",
        },
    )

    utilization = budget_service.get_budget_utilization(
        database_session,
        "user_a",
        date(2025, 3, 1),
    )
    assert utilization == {
        "Groceries": {
            "budget_cents": 30_000,
            "spent_cents": 25_000,
            "utilization_percent": Decimal("83.33"),
        }
    }


def test_seed_is_idempotent_for_the_sample_dataset(database_session: Session) -> None:
    first = seed_transactions(database_session)
    second = seed_transactions(database_session)
    assert first == {
        "users_inserted": 3,
        "transactions_inserted": 1_200,
        "transactions_total": 1_200,
    }
    assert second == {
        "users_inserted": 0,
        "transactions_inserted": 0,
        "transactions_total": 1_200,
    }
    assert database_session.scalar(
        select(func.count()).select_from(Transaction)
    ) == 1_200
    assert database_session.scalar(select(func.count()).select_from(Budget)) == 0
    sample = database_session.scalar(select(Transaction).limit(1))
    assert sample is not None
    assert sample.transaction_id.startswith("txn-")
