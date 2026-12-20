#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3.11 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements-dev.txt
printf 'Backend development requirements, including pwdlib[argon2], installed in backend/.venv.\n'
(cd frontend && npm ci)
