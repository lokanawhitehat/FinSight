# FinSight

FinSight is a local personal-finance application with a FastAPI and PostgreSQL backend, a reproducible synthetic transaction dataset, financial analytics, and a Next.js dashboard.

## Local setup

Open this folder in VS Code. Install Node.js 22 and Python 3.11.

```bash
bash scripts/setup.sh
```

The setup script creates `backend/.venv`, installs the backend requirements there, and installs the frontend dependencies from the lockfile.

Backend terminal: `cd backend && .venv/bin/python -m uvicorn app.main:app --reload --host 127.0.0.1`

Frontend terminal: `cd frontend && npm run dev`

The backend requirements include `pwdlib[argon2]` for Argon2id password hashing. `scripts/setup.sh` installs them into `backend/.venv`; it does not install packages into an already activated Conda environment. To use the `finsight` Conda environment instead, install and check dependencies with that environment's interpreter, then launch FastAPI with the same interpreter:

Use exactly one backend environment in a terminal: run the project `.venv` executable directly, or activate `finsight` and use its `python`. Do not activate Conda and then activate `backend/.venv` in the same shell.

```bash
conda activate finsight
python -m pip install -r backend/requirements.txt
python -m pip check
cd backend
python -m uvicorn app.main:app --reload --host 127.0.0.1
```

Visit http://127.0.0.1:3000 and http://127.0.0.1:8000/docs.

Copy `.env.example` to `.env` only if you do not already have a configured local environment. Keep the file private and set its permissions to owner-only. Generate a missing authentication rate-limit secret without printing it:

```bash
python3 - <<'PY'
from pathlib import Path
import secrets

env_file = Path(".env")
lines = env_file.read_text().splitlines() if env_file.exists() else []
configured = any(
    line.startswith("AUTH_RATE_LIMIT_SECRET=")
    and bool(line.split("=", 1)[1].strip())
    for line in lines
)
if not configured:
    secret = f"AUTH_RATE_LIMIT_SECRET={secrets.token_urlsafe(48)}"
    index = next(
        (i for i, line in enumerate(lines) if line.startswith("AUTH_RATE_LIMIT_SECRET=")),
        None,
    )
    if index is None:
        lines.append(secret)
    else:
        lines[index] = secret
    env_file.write_text("\n".join(lines).rstrip() + "\n")
env_file.chmod(0o600)
PY
```

Set `POSTGRES_PASSWORD` in the ignored `.env` using a secure local method; do not put it in a command argument, terminal transcript, chat, or source control. The password must match the existing local PostgreSQL volume.

## Copilot

Open Agent mode and ask it to read `.github/copilot-instructions.md` and `docs/` before continuing implementation.

## Phase 2: Dataset and analytics

The project includes 1,200 reproducible synthetic transactions spanning January–December 2025 in `data/sample/transactions.csv`. Regenerate the dataset with the default fixed seed:

```bash
cd backend && .venv/bin/python -m app.utils.data_generation
```

The backend analytics service cleans and validates transaction data and calculates completed-transaction totals, savings rate, monthly cash flow, category spending, daily averages, growth, budget utilization, and spending trends. All monetary values in the dataset and service outputs use integer cents; percentage and statistical values use `Decimal`. Analytics functions accept an optional `user_id` to scope calculations.

Explore the dataset and analytics in `notebooks/financial_analysis.ipynb` using the `backend/.venv` Python 3.11 kernel in a Jupyter-capable editor.

## Phase 3: PostgreSQL

The database schema, Alembic migration, user-scoped transaction and budget repositories, idempotent sample seeder, and database-backed analytics service are implemented.

Create a strong, unique local database password without sharing it in chat or source control. Copy `.env.example` to `.env` in the project root and set `POSTGRES_PASSWORD` in that local file. `.env` is ignored by Git.

```bash
docker compose up -d db
cd backend
.venv/bin/alembic upgrade head
.venv/bin/python -m app.database.seed
.venv/bin/python -m pytest -q
```

Run PostgreSQL-specific repository, integrity, rollback, seed-idempotency, and user-isolation tests in the dedicated `finsight_test` database with:

```bash
cd backend && .venv/bin/python ../scripts/run_postgres_tests.py
```

The test runner creates `finsight_test` only if it does not exist, refuses to modify it if it contains tables, and removes only its test tables after the run. It does not expose the database password or modify the seeded `finsight` database.

PostgreSQL is published on `127.0.0.1:5433` because the default host port 5432 may already be occupied. The Compose backend container connects to `db:5432` on the Compose network. The local backend configuration reads the root `.env`; do not commit it. The seed command is safe to repeat and ignores transaction IDs already present.

The schema includes `users`, `transactions`, and `budgets`, with foreign keys, user-scoped indexes, transaction/category/status/amount/currency constraints, and one budget per user/category/month. Repositories and services scope every record to the authenticated user. Database-derived analytics load only that user's rows and reuse the Phase 2 Pandas/NumPy engine.

## Phase 4: REST API

The versioned API is available under `/api/v1` and reads transactions and persisted budgets from PostgreSQL:

- `GET /api/v1/health` and `/api/v1/health/database`
- `GET /api/v1/dashboard/summary`, `/trends`, `/categories`, `/cash-flow`, and `/savings`
- `GET /api/v1/transactions` and `/api/v1/transactions/{transaction_id}`
- `GET /api/v1/income/breakdown` and `/api/v1/expenses/breakdown`
- `GET /api/v1/budgets/overview` and `/api/v1/reports/summary`

The legacy `GET /health` response is preserved. Interactive OpenAPI documentation is available at `http://127.0.0.1:8000/docs`.

Transaction history supports inclusive `start_date`/`end_date` or paired `month`/`year` filters, `type`, `category`, `min_amount_cents`, `max_amount_cents`, `search`, `sort_by`, `sort_order`, `page`, and `page_size` (maximum 100). Responses use integer cents, an ISO currency code, typed pagination metadata, and consistent JSON error bodies containing a request ID. Analytics count completed transactions for financial totals; transaction history counts all matching statuses.

Health checks are public; all financial endpoints require a validated server-side session and derive the owner ID from it. Client-supplied user IDs are never used as authorization. The services are configured for local development and must remain bound to `127.0.0.1`; do not expose them publicly. CORS is restricted to explicitly configured origins with credentials. Do not put credentials in source control; database and rate-limit secrets belong only in the ignored project-root `.env`.

Budget overview only reports budget rows that already exist; an empty list means no budget records are configured. It does not create budget or savings-goal records.

The default backend test suite uses an in-memory SQLite fixture for speed. The dedicated test runner exercises database integration tests against isolated PostgreSQL. Run all backend tests from the project root:

```bash
cd backend && .venv/bin/python -m pytest -q
```

## Phase 5: Interactive dashboard

The Next.js frontend includes Dashboard, Transactions, Income, Expenses, Budgets, Reports, and Settings pages with reusable cards, charts, filters, and transaction tables.

## Phase 6: Live API integration

The frontend now reads financial summaries, trends, category breakdowns, cash flow, savings, reports, persisted budgets, and transactions from the versioned FastAPI endpoints backed by PostgreSQL. The date range and available month/year filters are derived from the transaction data. Transaction search, sorting, filtering, and pagination run against the API. No browser fixture data is used for financial views.

The header and Settings page check application and database health. The profile comes from the authenticated account. Budget views display only persisted budget records; an empty API result remains an empty state.

Run the frontend locally from the project root:

```bash
cd frontend && npm run dev
```

The development and production-start scripts bind to `127.0.0.1` only. Open http://127.0.0.1:3000. Keep the backend bound to `127.0.0.1:8000`; neither unauthenticated service should be exposed to the network.

Validate the frontend with:

```bash
cd frontend
npm test
npm run lint
npm run typecheck
npm run build
npm audit
```

## Phase 7: Transaction and budget management

The local API now supports transaction and persisted monthly budget management:

- `POST /api/v1/transactions`, `PATCH /api/v1/transactions/{transaction_id}`, and `DELETE /api/v1/transactions/{transaction_id}`
- `GET /api/v1/budgets`, `GET /api/v1/budgets/{budget_id}`, `POST /api/v1/budgets`, `PATCH /api/v1/budgets/{budget_id}`, and `DELETE /api/v1/budgets/{budget_id}`

Transaction and budget amounts are submitted as integer cents by the API. The frontend forms accept dollars and convert decimal strings to cents before sending requests. Transaction amounts must be positive; budget amounts may be zero. Category/type combinations and month-start dates are validated, and a duplicate budget for a user/category/month returns a conflict. Writes commit through the service layer, roll back database errors, and derive ownership from the authenticated session. Successful writes refresh the dashboard, reports, transaction lists, and budget views through TanStack Query.

The existing schema already supports these operations, so Phase 7 does not add a migration. The `users`, `transactions`, and `budgets` tables retain their foreign keys, checks, indexes, and uniqueness rules. The original 1,200 synthetic transactions are preserved. No notes column or savings-goal model exists; notes and savings goals are not offered, and net savings are not represented as goal contributions.

The transaction and budget forms are available from the Transactions and Budgets pages. Confirm destructive actions in their dialogs. Budget utilization, remaining amounts, and overspending are calculated from persisted budget records and completed expenses for the selected month. No budget is fabricated when the persisted list is empty.

Write endpoints require an authenticated session, same-origin request, and session-bound CSRF token. Bind the backend and frontend to `127.0.0.1`; do not expose these services publicly.

Run backend and frontend tests plus static/build checks with the commands above. PostgreSQL integration and API tests run against the dedicated `finsight_test` database:

```bash
cd backend && .venv/bin/python ../scripts/run_postgres_tests.py
```

## Phase 8: Authentication and authorization

The application now supports registration, sign-in, sign-out, profile updates, and password changes. Authentication uses Argon2id password hashes and opaque, database-backed sessions. Browser credentials are held only in HTTP-only cookies; the frontend does not use localStorage for tokens. Mutating requests require an allowed `Origin` and the session's CSRF token. Authentication attempts are rate-limited using HMAC-derived identifiers.

Routes are under `/api/v1/auth`: register, login, logout, current profile, profile update, and password change. All financial APIs require a session and isolate transactions and budgets using the authenticated user ID. New accounts start with empty workspaces. The original 1,200 synthetic transactions remain assigned to their original legacy owners; they are not transferred to newly registered accounts, and no demo login credentials are included.

In development the session cookie is HTTP-only, `SameSite=Lax`, and scoped to the local app. Production settings use a `Secure` `__Host-` cookie and fail at startup without a rate-limit secret, PostgreSQL password, and explicit HTTPS CORS origins. Local use remains loopback-only. Automated checks passing does not certify production readiness.

Email verification and password recovery use expiring, single-use database tokens; only SHA-256 token hashes are persisted. The API sends links using configurable SMTP, with enumeration-safe responses and session revocation after a successful password reset. The local E2E runner starts an isolated Mailpit service and never sends real email. Production requires an operator-configured SMTP provider with STARTTLS. Use `/verify-email`, `/forgot-password`, and `/reset-password` for account actions. No refresh-token endpoint is used: sessions expire after a configured fixed lifetime and can be revoked at logout or password change.

Frontend login and registration are at `/login` and `/register`; profile and password settings are under Settings. Run the existing frontend and backend test commands above. Backend authentication tests cover enumeration-safe responses, password hashing/failures, session expiry/revocation, CSRF/origin enforcement, rate limiting, secure cookie flags, user isolation, and normalized email uniqueness.

## Phase 9: Testing, performance, and security validation

Phase 9 adds repeatable Playwright tests against an optimized local Next.js build and an isolated `finsight_test` PostgreSQL database. The test runner refuses unexpected database objects and cleans only the dedicated test schema. It does not modify the main seeded database.

Run the suites and checks from the project root:

```bash
cd backend
.venv/bin/python -m pytest -q --cov=app --cov-report=term-missing
.venv/bin/python ../scripts/run_postgres_tests.py
cd ../frontend
npm run test:coverage
npm run test:e2e
npm run lint
npm run typecheck
npm run build
npm audit
cd ..
backend/.venv/bin/python -m pip check
backend/.venv/bin/pip-audit -r backend/requirements.txt
backend/.venv/bin/pip-audit -r backend/requirements-dev.txt
backend/.venv/bin/bandit -q -ll -r backend/app
backend/.venv/bin/python scripts/run_performance_test.py
```

The standard E2E runner uses ports 3001/8001, an isolated Mailpit service, and a per-run Next.js output directory. It does not overwrite the active preview's `frontend/.next`. The runner checks ports before starting and never stops unrelated services.

The Locust benchmark creates a disposable 1,200-row synthetic dataset and temporary load-test credentials inside `finsight_test`, binds the API to loopback, and removes the test schema afterward. It never uses the seeded `finsight` database. Set `FINSIGHT_LOAD_USERS` and `FINSIGHT_LOAD_DURATION` to adjust the local benchmark workload.

See [docs/testing_strategy.md](./docs/testing_strategy.md), [docs/test_report.md](./docs/test_report.md), [docs/performance_report.md](./docs/performance_report.md), [docs/security_review.md](./docs/security_review.md), and [docs/deployment_readiness.md](./docs/deployment_readiness.md) for measured results, commands, limitations, and deployment blockers. Automated checks do not certify production readiness.

## Local Git baseline

This workspace has no Git metadata. To initialize a local repository and create a baseline commit after reviewing the ignored files:

```bash
git init
git add .
git status --short
git diff --cached --check
git diff --cached --stat
git commit -m "Initial FinSight baseline"
```

Confirm that `.env`, local database files, environments, and private/imported financial data are absent from the staged changes before committing. Keep this repository local; do not publish or push it without explicit approval.

## Phase 10: Deployment preparation (not deployed)

Phase 10 adds non-root multi-stage backend/frontend images, isolated local validation Compose, production-shaped Compose with an internal TLS-enabled PostgreSQL service, a one-shot migration job, Mailpit for local email testing, database backup/restore scripts, CI validation, and an inert deployment workflow template. All validation services use separate named volumes and loopback-only ports; the original `pgdata` volume is not referenced.

For isolated container smoke testing, configure synthetic test-only `PHASE10_VALIDATION_DB_PASSWORD` and `PHASE10_VALIDATION_AUTH_SECRET` values in the ignored root `.env`, then run:

```bash
docker compose --project-name finsight-phase10 -f docker-compose.validation.yml up --build -d
docker compose --project-name finsight-phase10 -f docker-compose.validation.yml ps
curl --fail http://127.0.0.1:18000/api/v1/health
curl --fail http://127.0.0.1:13000/login
docker compose --project-name finsight-phase10 -f docker-compose.validation.yml down
```

The final command intentionally preserves `finsight_phase10_validation_pgdata`; never add `-v`. See [docs/deployment_guide.md](./docs/deployment_guide.md) for the production-shaped configuration and HTTPS/secrets requirements, [docs/backup_recovery.md](./docs/backup_recovery.md) for restore procedures, [docs/ci_cd_pipeline.md](./docs/ci_cd_pipeline.md) for CI, [docs/cloud_architecture.md](./docs/cloud_architecture.md) for Azure architecture and indicative costs, [docs/monitoring.md](./docs/monitoring.md), and [docs/deployment_readiness.md](./docs/deployment_readiness.md).

Latest Phase 10 local validation: backend **59 passed / 88% coverage**, isolated PostgreSQL **41 passed**, frontend **44 passed / 52.23% line coverage**, and Playwright **13 passed**. Both Docker images built and the isolated stack passed health/login smoke checks; the production Compose configuration validated. See [docs/test_report.md](./docs/test_report.md) for precise scope and gaps.

No public deployment, GitHub publishing, paid resource provisioning, migration of the primary database, or modification/deletion of the original database volume has occurred. The auth email migration remains unapplied to the primary database. The workspace has no Git metadata. The application is not certified production-ready.
