#!/usr/bin/env python3
"""Safely prepare, reset, and clean the dedicated local test database."""

import os
import sys
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import create_engine, inspect, select, text, update
from sqlalchemy.orm import Session

BACKEND_ROOT = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import get_settings  # noqa: E402
from app.database.connection import Base  # noqa: E402
from app.models import (  # noqa: E402,F401
    AuthAttempt,
    AuthToken,
    Budget,
    Transaction,
    User,
    UserSession,
)

TEST_DATABASE_NAME = "finsight_test"
KNOWN_REVISIONS = {
    "0001_initial",
    "0002_authentication",
    "0003_email_verification_recovery",
}
KNOWN_TABLES = set(Base.metadata.tables) | {"alembic_version"}


def _test_database_url():
    return get_settings().database_url().set(database=TEST_DATABASE_NAME)


def _run_alembic(revision: str) -> None:
    import subprocess

    subprocess.run(
        [
            str(BACKEND_ROOT / ".venv" / "bin" / "alembic"),
            "upgrade" if revision == "head" else "downgrade",
            revision,
        ],
        cwd=BACKEND_ROOT,
        env={**os.environ, "POSTGRES_DB": TEST_DATABASE_NAME},
        check=True,
    )


def _create_test_database_if_missing() -> None:
    admin_url = get_settings().database_url().set(database="postgres")
    engine = create_engine(admin_url, pool_pre_ping=True)
    try:
        with engine.connect().execution_options(
            isolation_level="AUTOCOMMIT"
        ) as connection:
            exists = connection.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": TEST_DATABASE_NAME},
            ).scalar_one_or_none()
            if exists is None:
                connection.exec_driver_sql(f"CREATE DATABASE {TEST_DATABASE_NAME}")
    finally:
        engine.dispose()


def _inspect_test_database() -> tuple[list[str], str | None]:
    engine = create_engine(_test_database_url(), pool_pre_ping=True)
    try:
        with engine.connect() as connection:
            database_name = connection.scalar(text("SELECT current_database()"))
            if database_name != TEST_DATABASE_NAME:
                raise RuntimeError(
                    f"Refusing database operation against {database_name!r}"
                )
            tables = inspect(connection).get_table_names()
            unknown_tables = set(tables) - KNOWN_TABLES
            if unknown_tables:
                raise RuntimeError(
                    "Refusing to modify unexpected tables in the isolated test "
                    f"database: {', '.join(sorted(unknown_tables))}"
                )
            revision = (
                connection.scalar(text("SELECT version_num FROM alembic_version"))
                if "alembic_version" in tables
                else None
            )
            return tables, revision
    finally:
        engine.dispose()


def reset_test_database() -> None:
    _create_test_database_if_missing()
    tables, revision = _inspect_test_database()
    application_tables = set(tables) - {"alembic_version"}
    if application_tables and revision not in KNOWN_REVISIONS:
        raise RuntimeError(
            "Refusing to reset test tables without a recognized Alembic revision."
        )
    if revision is not None and revision not in KNOWN_REVISIONS:
        raise RuntimeError(f"Unrecognized test database revision: {revision!r}")
    if revision is not None:
        _run_alembic("base")

    tables, _ = _inspect_test_database()
    if set(tables) - {"alembic_version"}:
        raise RuntimeError("Alembic did not remove the isolated test schema.")
    if "alembic_version" in tables:
        _drop_version_table()
    if _inspect_test_database()[0]:
        raise RuntimeError("The isolated test database is not empty after reset.")


def cleanup_test_database() -> None:
    tables, revision = _inspect_test_database()
    if revision is not None:
        if revision not in KNOWN_REVISIONS:
            raise RuntimeError(f"Unrecognized test database revision: {revision!r}")
        _run_alembic("base")
    tables, _ = _inspect_test_database()
    if set(tables) - {"alembic_version"}:
        raise RuntimeError("Refusing to drop unexpected tables during test cleanup.")
    if "alembic_version" in tables:
        _drop_version_table()
    remaining_tables, _ = _inspect_test_database()
    if remaining_tables:
        raise RuntimeError(
            f"Test database cleanup left tables: {', '.join(remaining_tables)}"
        )


def _drop_version_table() -> None:
    engine = create_engine(_test_database_url(), pool_pre_ping=True)
    try:
        with engine.begin() as connection:
            database_name = connection.scalar(text("SELECT current_database()"))
            if database_name != TEST_DATABASE_NAME:
                raise RuntimeError(
                    f"Refusing cleanup against unexpected database {database_name!r}"
                )
            if "alembic_version" in inspect(connection).get_table_names():
                connection.exec_driver_sql("DROP TABLE alembic_version")
    finally:
        engine.dispose()


def expire_user_sessions(email: str) -> int:
    if get_settings().postgres_db != TEST_DATABASE_NAME:
        raise RuntimeError("Session expiration is limited to finsight_test.")
    engine = create_engine(_test_database_url(), pool_pre_ping=True)
    try:
        with Session(engine) as session:
            database_name = session.scalar(text("SELECT current_database()"))
            if database_name != TEST_DATABASE_NAME:
                raise RuntimeError(
                    f"Refusing session update against {database_name!r}"
                )
            user = session.scalar(select(User).where(User.email == email.lower()))
            if user is None:
                raise ValueError("No matching isolated test account exists.")
            result = session.execute(
                update(UserSession)
                .where(
                    UserSession.user_id == user.user_id,
                    UserSession.revoked_at.is_(None),
                )
                .values(expires_at=datetime.now(UTC))
            )
            session.commit()
            return result.rowcount or 0
    finally:
        engine.dispose()


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "expire-session":
        raise SystemExit(
            "Usage: test_database.py expire-session <isolated-test-account-email>"
        )
    print(f"Expired {expire_user_sessions(sys.argv[2])} isolated test session(s).")
