import os
from collections.abc import Iterator
from datetime import UTC, date, datetime

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.api.dependencies as dependencies
import app.services.auth_service as auth_service
from app.api.dependencies import get_db
from app.core.config import Settings, get_settings
from app.core.security import hash_password
from app.database.connection import Base
from app.main import app
from app.models import Budget, Transaction, User  # noqa: F401


@pytest.fixture
def database_session() -> Iterator[Session]:
    test_database_name = os.environ.get("FINSIGHT_TEST_DATABASE_NAME")
    if test_database_name:
        test_database_url = get_settings().database_url().set(
            database=test_database_name
        )
        engine = create_engine(test_database_url, pool_pre_ping=True)
    else:
        engine = create_engine(
            "sqlite+pysqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        _enable_sqlite_foreign_keys(engine)

    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = factory()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture
def api_client(
    database_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    outgoing_emails: list[tuple[str, str, str]],
) -> Iterator[TestClient]:
    database_session.add_all(
        [
            User(
                user_id="demo",
                email="demo@example.com",
                password_hash=hash_password("Correct Horse Battery Staple 7!"),
                display_name="Demo User",
                email_verified_at=datetime.now(UTC),
            ),
            User(user_id="other"),
        ]
    )
    database_session.add_all(
        [
            Transaction(
                transaction_id="demo-income",
                user_id="demo",
                transaction_date=date(2025, 1, 5),
                transaction_type="income",
                category="Salary",
                subcategory="Payroll",
                description="Monthly pay",
                amount_cents=100_000,
                payment_method="Bank Transfer",
                currency="USD",
                transaction_status="completed",
            ),
            Transaction(
                transaction_id="demo-expense",
                user_id="demo",
                transaction_date=date(2025, 1, 10),
                transaction_type="expense",
                category="Groceries",
                subcategory="Food",
                description="Weekly shop",
                amount_cents=25_000,
                payment_method="Debit Card",
                currency="USD",
                transaction_status="completed",
            ),
            Transaction(
                transaction_id="other-income",
                user_id="other",
                transaction_date=date(2025, 1, 5),
                transaction_type="income",
                category="Salary",
                subcategory="Payroll",
                description="Other user pay",
                amount_cents=900_000,
                payment_method="Bank Transfer",
                currency="USD",
                transaction_status="completed",
            ),
        ]
    )
    database_session.commit()

    def override_db() -> Iterator[Session]:
        yield database_session

    settings = Settings(
        auth_rate_limit_secret=SecretStr("isolated-test-rate-limit-key"),
    )
    monkeypatch.setattr(dependencies, "get_settings", lambda: settings)
    monkeypatch.setattr(auth_service, "get_settings", lambda: settings)
    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as client:
            client.headers.update({"Origin": "http://localhost:3000"})
            login = client.post(
                "/api/v1/auth/login",
                json={
                    "email": "demo@example.com",
                    "password": "Correct Horse Battery Staple 7!",
                },
            )
            assert login.status_code == 200
            client.headers.update({"X-CSRF-Token": login.json()["csrf_token"]})
            yield client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def outgoing_emails(
    monkeypatch: pytest.MonkeyPatch,
) -> list[tuple[str, str, str]]:
    messages: list[tuple[str, str, str]] = []
    monkeypatch.setattr(auth_service, "ensure_email_transport", lambda: None)
    monkeypatch.setattr(
        auth_service,
        "send_action_email",
        lambda recipient, subject, body: messages.append(
            (recipient, subject, body)
        ),
    )
    return messages


def _enable_sqlite_foreign_keys(engine: Engine) -> None:
    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
