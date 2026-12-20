#!/usr/bin/env python3
"""Run Playwright against the dedicated local finsight_test database."""

import os
import shutil
import socket
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = PROJECT_ROOT / "backend"
FRONTEND_ROOT = PROJECT_ROOT / "frontend"
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(BACKEND_ROOT))

TEST_DATABASE_NAME = "finsight_test"
MAILPIT_COMPOSE = PROJECT_ROOT / "docker-compose.email-test.yml"
MAILPIT_API_URL = "http://127.0.0.1:18025/api/v1/info"
MAILPIT_PROJECT = f"finsight-e2e-mail-{os.getpid()}"
DIST_DIR = f".next-e2e-{os.getpid()}"


def _require_free_port(port: int) -> None:
    with socket.socket() as listener:
        try:
            listener.bind(("127.0.0.1", port))
        except OSError as error:
            raise RuntimeError(
                f"Required E2E port {port} is already in use; no process was stopped."
            ) from error


def _start_mailpit() -> None:
    subprocess.run(
        [
            "docker",
            "compose",
            "--project-name",
            MAILPIT_PROJECT,
            "--file",
            str(MAILPIT_COMPOSE),
            "up",
            "--detach",
        ],
        cwd=PROJECT_ROOT,
        check=True,
    )
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        try:
            with urlopen(MAILPIT_API_URL, timeout=2):
                return
        except (OSError, URLError):
            time.sleep(1)
    raise RuntimeError("The isolated Mailpit email test service did not become ready.")


def _stop_mailpit() -> None:
    subprocess.run(
        [
            "docker",
            "compose",
            "--project-name",
            MAILPIT_PROJECT,
            "--file",
            str(MAILPIT_COMPOSE),
            "down",
        ],
        cwd=PROJECT_ROOT,
        check=False,
    )


def main() -> int:
    for port in (3001, 8001, 11025, 18025):
        _require_free_port(port)
    os.environ["POSTGRES_DB"] = TEST_DATABASE_NAME
    os.environ["APP_ENVIRONMENT"] = "development"
    os.environ["NEXT_PUBLIC_FINSIGHT_API_URL"] = (
        "http://127.0.0.1:8001/api/v1"
    )
    os.environ["NEXT_DIST_DIR"] = DIST_DIR
    os.environ["FINSIGHT_PROJECT_ROOT"] = str(PROJECT_ROOT)
    from scripts.test_database import cleanup_test_database, reset_test_database

    reset_test_database()
    test_result = 1
    mailpit_started = True
    try:
        _start_mailpit()
        alembic = BACKEND_ROOT / ".venv" / "bin" / "alembic"
        subprocess.run(
            [str(alembic), "upgrade", "head"],
            cwd=BACKEND_ROOT,
            env=os.environ.copy(),
            check=True,
        )
        subprocess.run(
            ["npm", "run", "build"],
            cwd=FRONTEND_ROOT,
            env=os.environ.copy(),
            check=True,
        )
        result = subprocess.run(
            ["npm", "exec", "--", "playwright", "test", *sys.argv[1:]],
            cwd=FRONTEND_ROOT,
            env=os.environ.copy(),
            check=False,
        )
        test_result = result.returncode
    finally:
        try:
            cleanup_test_database()
        finally:
            if mailpit_started:
                _stop_mailpit()
            shutil.rmtree(FRONTEND_ROOT / DIST_DIR, ignore_errors=True)
    return test_result


if __name__ == "__main__":
    raise SystemExit(main())
