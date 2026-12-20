#!/usr/bin/env python3
"""Restore a backup only into a new, explicitly isolated restore-test database."""

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, func, inspect, select, text

RESTORE_DATABASE_PREFIX = "finsight_restore_test_"
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.core.config import Settings
from app.models import Transaction


def _client_major(*, docker_container: str | None) -> int:
    command = (
        ["docker", "exec", docker_container, "pg_restore", "--version"]
        if docker_container
        else ["pg_restore", "--version"]
    )
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True,
    )
    return int(result.stdout.strip().rsplit(" ", maxsplit=1)[-1].split(".")[0])


def _server_major(database_url) -> int:
    engine = create_engine(database_url, pool_pre_ping=True)
    try:
        with engine.connect() as connection:
            version = int(connection.scalar(text("SHOW server_version_num")))
            return version // 10_000
    finally:
        engine.dispose()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backup", type=Path)
    parser.add_argument("--target-database", required=True)
    parser.add_argument(
        "--env-file",
        type=Path,
        help="Settings file (defaults to the project-root .env)",
    )
    parser.add_argument(
        "--docker-container",
        help="Use pg_restore inside a running PostgreSQL container with a matching client.",
    )
    parser.add_argument("--expected-transaction-count", type=int)
    parser.add_argument(
        "--expected-owner-count",
        action="append",
        default=[],
        metavar="USER_ID=COUNT",
    )
    arguments = parser.parse_args()
    target_database = arguments.target_database
    if not re.fullmatch(r"finsight_restore_test_[a-z0-9_]{1,32}", target_database):
        raise SystemExit(
            f"Target database must start with {RESTORE_DATABASE_PREFIX!r} "
            "and contain only lowercase letters, digits, or underscores."
        )

    backup_path = arguments.backup.expanduser().resolve()
    if not backup_path.is_file():
        raise SystemExit(f"Backup file does not exist: {backup_path}")
    pg_restore = shutil.which("pg_restore")
    docker = shutil.which("docker") if arguments.docker_container else None
    if arguments.docker_container and docker is None:
        raise SystemExit("docker is required when --docker-container is specified.")
    if not arguments.docker_container and pg_restore is None:
        raise SystemExit("pg_restore is required; install the PostgreSQL client tools.")

    settings = (
        Settings()
        if arguments.env_file is None
        else Settings(_env_file=arguments.env_file.expanduser().resolve())
    )
    if settings.postgres_password is None:
        raise SystemExit("POSTGRES_PASSWORD must be configured.")
    admin_url = settings.database_url().set(database="postgres")
    server_major = _server_major(admin_url)
    client_major = _client_major(docker_container=arguments.docker_container)
    if client_major != server_major:
        raise SystemExit(
            f"PostgreSQL server major {server_major} requires a matching pg_restore "
            f"client; found major {client_major}. Use --docker-container if "
            "that container has the matching PostgreSQL tools."
        )
    admin_engine = create_engine(
        admin_url,
        pool_pre_ping=True,
    )
    try:
        with admin_engine.connect().execution_options(
            isolation_level="AUTOCOMMIT"
        ) as connection:
            if connection.scalar(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": target_database},
            ):
                raise SystemExit(
                    f"Refusing to overwrite existing restore database "
                    f"{target_database!r}."
                )
            quoted_database = (
                inspect(connection).dialect.identifier_preparer.quote(target_database)
            )
            connection.exec_driver_sql(f"CREATE DATABASE {quoted_database}")
    finally:
        admin_engine.dispose()

    url = settings.database_url().set(database=target_database)
    process_env = {**os.environ}
    if not arguments.docker_container:
        process_env["PGPASSWORD"] = settings.postgres_password.get_secret_value()
        process_env["PGSSLMODE"] = settings.postgres_sslmode
        if settings.postgres_sslrootcert:
            process_env["PGSSLROOTCERT"] = settings.postgres_sslrootcert
    restore_command = (
        [
            docker or "docker",
            "exec",
            "--interactive",
            arguments.docker_container,
            "pg_restore",
            "--exit-on-error",
            "--no-owner",
            "--no-acl",
            "--username",
            url.username or "",
            "--no-password",
            "--dbname",
            target_database,
        ]
        if arguments.docker_container
        else [
            pg_restore or "pg_restore",
            "--exit-on-error",
            "--no-owner",
            "--no-acl",
            "--host",
            url.host or "localhost",
            "--port",
            str(url.port or 5432),
            "--username",
            url.username or "",
            "--no-password",
            "--dbname",
            target_database,
            str(backup_path),
        ]
    )
    if arguments.docker_container:
        with backup_path.open("rb") as source:
            subprocess.run(
                restore_command,
                env=process_env,
                stdin=source,
                check=True,
            )
    else:
        subprocess.run(restore_command, env=process_env, check=True)

    engine = create_engine(url, pool_pre_ping=True)
    try:
        with engine.connect() as connection:
            actual_database = connection.scalar(text("SELECT current_database()"))
            if actual_database != target_database:
                raise RuntimeError("Restore verification connected to an unexpected database.")
            if "transactions" not in inspect(connection).get_table_names():
                raise RuntimeError("Restored database has no transactions table.")
            transaction_count = connection.scalar(
                select(func.count()).select_from(Transaction)
            )
            owner_counts = connection.execute(
                select(Transaction.user_id, func.count())
                .group_by(Transaction.user_id)
                .order_by(Transaction.user_id)
            ).all()
            counts_by_owner = {
                owner_id: owner_count for owner_id, owner_count in owner_counts
            }
    finally:
        engine.dispose()

    expected_owner_counts: dict[str, int] = {}
    for pair in arguments.expected_owner_count:
        user_id, separator, raw_count = pair.partition("=")
        if not separator or not user_id or not raw_count.isdecimal():
            raise SystemExit("--expected-owner-count must be USER_ID=COUNT.")
        expected_owner_counts[user_id] = int(raw_count)
    if (
        arguments.expected_transaction_count is not None
        and transaction_count != arguments.expected_transaction_count
    ):
        raise RuntimeError(
            f"Expected {arguments.expected_transaction_count} transactions; "
            f"restored {transaction_count}."
        )
    if expected_owner_counts and counts_by_owner != expected_owner_counts:
        raise RuntimeError(
            f"Expected owner counts {expected_owner_counts}; "
            f"restored {counts_by_owner}."
        )

    print(f"Restored isolated database: {target_database}")
    print(f"Transactions verified: {transaction_count}")
    print(f"Owner counts: {counts_by_owner}")
    print("The isolated restore database was retained; remove it only after review.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
