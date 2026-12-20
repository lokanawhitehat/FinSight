#!/usr/bin/env python3
"""Create a permission-restricted PostgreSQL custom-format backup."""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import create_engine, text

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.core.config import Settings


def _client_major(command: list[str], *, docker_container: str | None) -> int:
    version_command = (
        ["docker", "exec", docker_container, "pg_dump", "--version"]
        if docker_container
        else [command[0], "--version"]
    )
    result = subprocess.run(
        version_command,
        capture_output=True,
        text=True,
        check=True,
    )
    return int(result.stdout.strip().rsplit(" ", maxsplit=1)[-1].split(".")[0])


def _server_major(settings: Settings) -> int:
    engine = create_engine(settings.database_url(), pool_pre_ping=True)
    try:
        with engine.connect() as connection:
            version = int(connection.scalar(text("SHOW server_version_num")))
            return version // 10_000
    finally:
        engine.dispose()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        help="Backup destination (defaults to backups/finsight_<UTC timestamp>.dump)",
    )
    parser.add_argument(
        "--env-file",
        type=Path,
        help="Settings file (defaults to the project-root .env)",
    )
    parser.add_argument(
        "--docker-container",
        help="Use pg_dump inside a running PostgreSQL container with a matching client.",
    )
    arguments = parser.parse_args()
    pg_dump = shutil.which("pg_dump")
    docker = shutil.which("docker") if arguments.docker_container else None
    if arguments.docker_container and docker is None:
        raise SystemExit("docker is required when --docker-container is specified.")
    if not arguments.docker_container and pg_dump is None:
        raise SystemExit("pg_dump is required; install the PostgreSQL client tools.")

    settings = (
        Settings()
        if arguments.env_file is None
        else Settings(_env_file=arguments.env_file.expanduser().resolve())
    )
    if settings.postgres_password is None:
        raise SystemExit("POSTGRES_PASSWORD must be configured.")
    server_major = _server_major(settings)
    client_major = _client_major(
        [pg_dump or ""],
        docker_container=arguments.docker_container,
    )
    if client_major != server_major:
        raise SystemExit(
            f"PostgreSQL server major {server_major} requires a matching pg_dump "
            f"client; found major {client_major}. Use --docker-container if "
            "that container has the matching PostgreSQL tools."
        )
    destination = arguments.output or (
        PROJECT_ROOT
        / "backups"
        / f"finsight_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}.dump"
    )
    destination = destination.expanduser().resolve()
    destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    destination.parent.chmod(0o700)
    if destination.exists():
        raise SystemExit(f"Refusing to overwrite existing backup: {destination}")

    descriptor, temporary_name = tempfile.mkstemp(
        prefix=".finsight-backup-",
        suffix=".tmp",
        dir=destination.parent,
    )
    os.close(descriptor)
    temporary_path = Path(temporary_name)
    url = settings.database_url()
    process_env = {**os.environ}
    if not arguments.docker_container:
        process_env["PGPASSWORD"] = settings.postgres_password.get_secret_value()
        process_env["PGSSLMODE"] = settings.postgres_sslmode
        if settings.postgres_sslrootcert:
            process_env["PGSSLROOTCERT"] = settings.postgres_sslrootcert
    dump_command = (
        [
            docker or "docker",
            "exec",
            arguments.docker_container,
            "pg_dump",
            "--format=custom",
            "--no-owner",
            "--no-acl",
            "--no-password",
            "--username",
            url.username or "",
            "--dbname",
            url.database or "",
        ]
        if arguments.docker_container
        else [
            pg_dump or "pg_dump",
            "--format=custom",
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
            url.database or "",
        ]
    )
    try:
        with temporary_path.open("wb") as target:
            subprocess.run(
                [*dump_command, "--file", str(temporary_path)]
                if not arguments.docker_container
                else dump_command,
                env=process_env,
                stdout=None if not arguments.docker_container else target,
                check=True,
            )
        temporary_path.chmod(0o600)
        os.link(temporary_path, destination)
    finally:
        temporary_path.unlink(missing_ok=True)

    print(f"PostgreSQL backup created: {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
