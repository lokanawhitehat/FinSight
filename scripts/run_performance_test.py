#!/usr/bin/env python3
"""Run a bounded Locust benchmark against the isolated PostgreSQL test database."""

import csv
import json
import os
import secrets
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from sqlalchemy import create_engine, func, select, text
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = PROJECT_ROOT / "backend"
TEST_DATABASE_NAME = "finsight_test"
LOAD_USERS = int(os.environ.get("FINSIGHT_LOAD_USERS", "5"))
LOAD_DURATION = os.environ.get("FINSIGHT_LOAD_DURATION", "30s")

sys.path.insert(0, str(BACKEND_ROOT))
sys.path.insert(0, str(PROJECT_ROOT))


def _wait_for_api(url: str, server: subprocess.Popen[bytes]) -> None:
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if server.poll() is not None:
            raise RuntimeError("The isolated API process exited before becoming ready.")
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except (OSError, urllib.error.URLError):
            time.sleep(0.25)
    raise TimeoutError("The isolated API did not become ready within 30 seconds.")


def _verify_load_login(email: str, password: str) -> None:
    request = urllib.request.Request(
        "http://127.0.0.1:8002/api/v1/auth/login",
        data=json.dumps({"email": email, "password": password}).encode(),
        headers={
            "Content-Type": "application/json",
            "Origin": "http://127.0.0.1:3000",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            if response.status != 200:
                raise RuntimeError("The local load-test login preflight failed.")
    except urllib.error.HTTPError as error:
        payload = json.loads(error.read())
        error_code = payload.get("error", {}).get("code", "unknown")
        raise RuntimeError(
            f"Load-test login preflight returned HTTP {error.code} ({error_code})."
        ) from None


def _seed_and_validate(database_url: URL, password: str) -> dict[str, object]:
    from app.core.security import hash_password, verify_password
    from app.database.seed import seed_transactions
    from app.models import Transaction, User
    from app.services.analytics_service import (
        net_cash_flow,
        total_expenses,
        total_income,
    )

    engine = create_engine(database_url, pool_pre_ping=True)
    try:
        with Session(engine) as session:
            result = seed_transactions(session)
            account = session.get(User, "user_001")
            if account is None:
                raise RuntimeError("The synthetic dataset has no user_001 account.")
            account.email = "phase9-load-test@example.com"
            account.display_name = "Synthetic load-test user"
            account.password_hash = hash_password(password)
            session.commit()
            session.refresh(account)
            if account.email != "phase9-load-test@example.com":
                raise AssertionError(
                    "The isolated load-test email did not persist; "
                    f"stored value is {account.email!r}."
                )
            if not verify_password(password, account.password_hash or ""):
                raise AssertionError(
                    "The isolated load-test password hash did not verify."
                )

            rows = list(
                session.scalars(
                    select(Transaction).where(Transaction.user_id == account.user_id)
                )
            )
            records = [
                {
                    field: getattr(row, field)
                    for field in (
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
                    )
                }
                for row in rows
            ]
            import pandas as pd

            frame = pd.DataFrame.from_records(records)
            pandas_totals = {
                "income_cents": total_income(frame),
                "expenses_cents": total_expenses(frame),
                "net_cash_flow_cents": net_cash_flow(frame),
            }
            database_totals = dict(
                session.execute(
                    select(
                        Transaction.transaction_type,
                        func.sum(Transaction.amount_cents),
                    )
                    .where(
                        Transaction.user_id == account.user_id,
                        Transaction.transaction_status == "completed",
                    )
                    .group_by(Transaction.transaction_type)
                ).all()
            )
            independent_totals = {
                "income_cents": int(database_totals.get("income", 0)),
                "expenses_cents": int(database_totals.get("expense", 0)),
            }
            independent_totals["net_cash_flow_cents"] = (
                independent_totals["income_cents"]
                - independent_totals["expenses_cents"]
            )
            if pandas_totals != independent_totals:
                raise AssertionError(
                    "Pandas analytics differ from independent PostgreSQL totals."
                )

            total_transactions = session.scalar(
                select(func.count()).select_from(Transaction)
            )
            plan = session.execute(
                text(
                    "EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) "
                    "SELECT transaction_id, transaction_date, amount_cents "
                    "FROM transactions "
                    "WHERE user_id = :user_id "
                    "ORDER BY transaction_date DESC LIMIT 25"
                ),
                {"user_id": account.user_id},
            ).scalars().all()
            return {
                "seed": result,
                "dataset_rows": total_transactions,
                "owner_rows": len(rows),
                "analytics_cents": pandas_totals,
                "transaction_query_plan": plan,
            }
    finally:
        engine.dispose()


def _monitor_active_connections(
    database_url: URL,
    stop: threading.Event,
) -> list[int]:
    engine = create_engine(database_url, pool_pre_ping=True)
    counts: list[int] = []
    try:
        with engine.connect() as connection:
            while not stop.is_set():
                count = connection.scalar(
                    text(
                        "SELECT count(*) FROM pg_stat_activity "
                        "WHERE datname = current_database() "
                        "AND pid <> pg_backend_pid()"
                    )
                )
                counts.append(int(count or 0))
                stop.wait(0.02)
    finally:
        engine.dispose()
    return counts


def _locust_summary(stats_path: Path) -> dict[str, str]:
    with stats_path.open(newline="") as file:
        rows = list(csv.DictReader(file))
    aggregate = next((row for row in rows if row["Name"] == "Aggregated"), None)
    if aggregate is None:
        raise RuntimeError("Locust did not produce an aggregate statistics row.")
    return {
        key: aggregate[key]
        for key in (
            "Request Count",
            "Failure Count",
            "Median Response Time",
            "95%",
            "99%",
            "Requests/s",
        )
    }


def main() -> int:
    if LOAD_USERS < 1:
        raise ValueError("FINSIGHT_LOAD_USERS must be at least one.")
    os.environ["POSTGRES_DB"] = TEST_DATABASE_NAME
    os.environ["APP_ENVIRONMENT"] = "development"
    from app.core.config import get_settings
    from scripts.test_database import cleanup_test_database, reset_test_database

    reset_test_database()
    server: subprocess.Popen[bytes] | None = None
    server_log = None
    try:
        environment = os.environ.copy()
        environment["POSTGRES_DB"] = TEST_DATABASE_NAME
        environment["APP_ENVIRONMENT"] = "development"
        environment["FINSIGHT_LOAD_TEST_EMAIL"] = "phase9-load-test@example.com"
        password = secrets.token_urlsafe(32)
        environment["FINSIGHT_LOAD_TEST_PASSWORD"] = password

        subprocess.run(
            [str(BACKEND_ROOT / ".venv" / "bin" / "alembic"), "upgrade", "head"],
            cwd=BACKEND_ROOT,
            env=environment,
            check=True,
        )
        database_url = get_settings().database_url().set(database=TEST_DATABASE_NAME)
        setup = _seed_and_validate(database_url, password)
        if setup["dataset_rows"] != 1200:
            raise AssertionError("Performance database must contain exactly 1,200 rows.")

        server_log = tempfile.TemporaryFile()
        server = subprocess.Popen(
            [
                str(BACKEND_ROOT / ".venv" / "bin" / "python"),
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                "8002",
            ],
            cwd=BACKEND_ROOT,
            env=environment,
            stdout=server_log,
            stderr=subprocess.STDOUT,
        )
        _wait_for_api("http://127.0.0.1:8002/api/v1/health/database", server)
        _verify_load_login(environment["FINSIGHT_LOAD_TEST_EMAIL"], password)

        with tempfile.TemporaryDirectory(prefix="finsight-locust-") as output_dir:
            csv_prefix = str(Path(output_dir) / "locust")
            stop_monitor = threading.Event()
            connection_counts: list[int] = []

            def monitor() -> None:
                connection_counts.extend(
                    _monitor_active_connections(database_url, stop_monitor)
                )

            monitor_thread = threading.Thread(target=monitor, daemon=True)
            monitor_thread.start()
            result = subprocess.run(
                [
                    str(BACKEND_ROOT / ".venv" / "bin" / "locust"),
                    "-f",
                    str(PROJECT_ROOT / "scripts" / "locustfile.py"),
                    "--headless",
                    "--host",
                    "http://127.0.0.1:8002",
                    "--users",
                    str(LOAD_USERS),
                    "--spawn-rate",
                    "1",
                    "--run-time",
                    LOAD_DURATION,
                    "--csv",
                    csv_prefix,
                    "--exit-code-on-error",
                    "1",
                ],
                cwd=PROJECT_ROOT,
                env=environment,
                capture_output=True,
                text=True,
                check=False,
            )
            stop_monitor.set()
            monitor_thread.join(timeout=3)
            if result.stdout:
                print(result.stdout)
            if result.stderr:
                print(result.stderr, file=sys.stderr)
            if result.returncode:
                return result.returncode

            metrics = _locust_summary(Path(f"{csv_prefix}_stats.csv"))
            report = {
                "platform": sys.platform,
                "python": sys.version.split()[0],
                "test_database": TEST_DATABASE_NAME,
                "dataset_transactions": setup["dataset_rows"],
                "owner_transactions": setup["owner_rows"],
                "concurrent_users": LOAD_USERS,
                "duration": LOAD_DURATION,
                "locust": metrics,
                "peak_database_connections_sampled": max(
                    connection_counts,
                    default=0,
                ),
                "database_connection_sample_interval_ms": 20,
                "pool_configuration": "SQLAlchemy default QueuePool (size 5, max overflow 10)",
                "database_query_plan": setup["transaction_query_plan"],
                "financial_cross_check_cents": setup["analytics_cents"],
            }
            print("PERFORMANCE_RESULT " + json.dumps(report, sort_keys=True))
            if int(metrics["Failure Count"]) != 0:
                return 1
        return 0
    finally:
        if server is not None:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=5)
        if server_log is not None:
            server_log.close()
        cleanup_test_database()


if __name__ == "__main__":
    raise SystemExit(main())
