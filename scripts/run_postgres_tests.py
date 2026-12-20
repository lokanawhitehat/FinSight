#!/usr/bin/env python3
"""Run PostgreSQL integration tests in a dedicated, isolated database."""

import os
import sys
from pathlib import Path

from sqlalchemy import create_engine, inspect, text

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = PROJECT_ROOT / "backend"
sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import get_settings  # noqa: E402

TEST_DATABASE_NAME = "finsight_test"


def prepare_test_database() -> None:
    settings = get_settings()
    admin_url = settings.database_url().set(database="postgres")
    admin_engine = create_engine(admin_url, pool_pre_ping=True)
    try:
        with admin_engine.connect().execution_options(
            isolation_level="AUTOCOMMIT"
        ) as connection:
            exists = connection.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": TEST_DATABASE_NAME},
            ).scalar_one_or_none()
            if exists is None:
                connection.exec_driver_sql(f"CREATE DATABASE {TEST_DATABASE_NAME}")
    finally:
        admin_engine.dispose()

    test_url = settings.database_url().set(database=TEST_DATABASE_NAME)
    test_engine = create_engine(test_url, pool_pre_ping=True)
    try:
        existing_tables = inspect(test_engine).get_table_names()
        if existing_tables:
            raise RuntimeError(
                f"Refusing to modify non-empty isolated test database "
                f"{TEST_DATABASE_NAME!r}; found tables."
            )
    finally:
        test_engine.dispose()

def main() -> int:
    os.chdir(BACKEND_ROOT)
    prepare_test_database()
    os.environ["FINSIGHT_TEST_DATABASE_NAME"] = TEST_DATABASE_NAME
    import pytest

    return int(
        pytest.main(
            [
                "-q",
                "tests/test_database_integration.py",
                "tests/test_api.py",
                "tests/test_auth.py",
            ]
        )
    )


if __name__ == "__main__":
    raise SystemExit(main())
