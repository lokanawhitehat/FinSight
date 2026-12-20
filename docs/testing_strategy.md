# Testing Strategy

FinSight uses layered tests so business logic, API authorization, PostgreSQL behavior, browser workflows, and local performance can be checked independently without altering the seeded database.

## Test layers

- **Backend unit/API:** pytest uses an in-memory SQLite fixture for isolated service, validation, authentication, and API behavior. The full suite includes financial precision, empty/zero-income cases, write rollback, CSRF/origin enforcement, rate limiting, session lifecycle, and owner isolation.
- **PostgreSQL integration:** `scripts.run_postgres_tests` runs the PostgreSQL-specific repository/API/auth tests against `finsight_test`.
- **Frontend unit/component:** Vitest and Testing Library cover API behavior, formatting, forms, filters, query-cache behavior, session components, and selected pages. Playwright files are excluded from Vitest discovery.
- **Browser E2E:** Playwright builds the optimized Next.js app into a per-run `.next-e2e-*` directory, starts FastAPI on loopback, uses a dedicated Mailpit Compose project, resets only the known isolated test schema, and cleans the schema and Mailpit service after the run. Accounts and financial records are synthetic and per-run.
- **Performance:** Locust exercises authenticated read endpoints against 1,200 synthetic transactions in `finsight_test`. The runner creates a temporary account, checks SQL/Pandas totals, records a safe EXPLAIN ANALYZE plan, and removes the test schema.
- **Static checks:** Existing validation tools include ESLint, TypeScript, `pip check`, `pip-audit`, `npm audit`, and Bandit.

## Commands

From the project root:

```bash
cd backend
.venv/bin/python -m pytest -q --cov=app --cov-report=term-missing
.venv/bin/python ../scripts/run_postgres_tests.py
cd ..
backend/.venv/bin/python -m pip check
backend/.venv/bin/pip-audit -r backend/requirements.txt
backend/.venv/bin/pip-audit -r backend/requirements-dev.txt
backend/.venv/bin/bandit -ll -r backend/app
backend/.venv/bin/python scripts/run_performance_test.py
cd frontend
npm run test:coverage
npm run test:e2e
npm run lint
npm run typecheck
npm run build
npm audit --audit-level=low
```

Run `npm run test:e2e -- --grep="test title"` to select a browser test. The E2E runner accepts Playwright arguments after `--`. It compiles the frontend with the isolated API URL, serves the production build on `127.0.0.1:3001`, uses API port `8001`, and starts local Mailpit on `127.0.0.1:11025`/`18025`. It checks that these ports are free and fails without stopping anything if they are occupied. The performance runner uses API port `8002`.

## Isolation and cleanup

`finsight_test` is reserved for destructive test use. The runners check database identity, known tables, and Alembic revisions before changing it. The E2E and performance runners clean recognized test tables in `finally` blocks. PostgreSQL integration tests refuse to run if the test database already has tables. None of these commands should be aimed at `finsight`.

The synthetic base dataset is regenerated from the fixed seed. Load-test account credentials are generated in memory for each run, are not printed, and are removed with the isolated schema.

The E2E runner uses a dedicated build directory and does not overwrite `frontend/.next`, so it can be used while the user's development server is running. It still requires free test ports and Docker for the isolated Mailpit service.

## Coverage targets and limitations

Prioritize authentication/authorization, persisted financial writes, integer-cent calculations, rollback behavior, user scope, and budget utilization. The target of 80% is for critical backend business modules where practical, not an assertion that every route or UI component has that level of coverage. Current measured coverage and material gaps are in [test_report.md](./test_report.md).

## Latest Phase 10 results

The final local runs completed with backend **59 passed / 88% coverage**, PostgreSQL integration/API/authentication **41 passed**, frontend **44 passed across 18 files / 52.23% line coverage**, and Playwright **13 passed**. TypeScript, ESLint, `pip check`, Python/npm dependency audits, and medium/high Bandit checks passed. The full Phase 10 results and limitations are recorded in [test_report.md](./test_report.md).

Vitest coverage includes all frontend source files, including large pages and chart components that have no direct component tests. E2E improves behavior coverage but is not merged into the Vitest coverage percentage. Automated axe checks cover login, dashboard, and account-recovery pages; automated scans do not replace manual keyboard, screen-reader, and contrast review.
