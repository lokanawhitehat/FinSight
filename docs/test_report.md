# Phase 10 Validation Report

## Environment and data safety

Validation ran locally on macOS/Apple Silicon with Python 3.11.15, PostgreSQL 16.16, Node.js 22.20.0, Playwright 1.66.0, and Chromium. Synthetic accounts and financial records were used. The existing frontend/backend services and primary PostgreSQL container were left running.

The primary database remains at revision `0002_authentication` with **1,200 transactions** and exact owner counts `user_001=416`, `user_002=407`, `user_003=377`. Migration `0003_email_verification_recovery` was not applied to it. PostgreSQL integration and Playwright used only `finsight_test`; its schema was cleaned. The backup restore copy was verified and then removed. The original `finsight_pgdata` volume was neither modified nor removed.

## Final automated results

| Area | Result |
|---|---|
| Backend pytest | **59 passed**; **88% total statement coverage** |
| Critical backend line coverage | Analytics **100%**, auth service **81%**, transactions **85%**, budgets **77%**, transaction repository **87%**, budget repository **87%** |
| PostgreSQL integration/API/auth | **41 passed** |
| Frontend Vitest | **44 passed across 18 files** |
| Frontend coverage | **50.83% statements, 52.23% lines, 44.31% branches, 47.88% functions** |
| Playwright production-build E2E | **13 passed** |
| Frontend TypeScript | Passed |
| ESLint | Passed |
| Next.js production build | Passed inside the isolated Playwright build directory and Docker image build; the active dev server's `.next` directory was not overwritten |
| `pip check` | No broken requirements |
| `pip-audit` runtime and development requirements | No known vulnerabilities |
| `npm audit --audit-level=low` | 0 vulnerabilities |
| Bandit | 0 medium/high; five low-severity, medium-confidence B105 placeholder examples reviewed individually |
| Frontend axe scans | No violations in audited login, dashboard, and recovery pages |
| CSP/security headers | Browser assertions passed for nonce CSP, HSTS, no-store, frame/MIME/referrer/permissions protections |
| Production Compose configuration | `docker compose config --quiet` passed with synthetic placeholder values |
| Container build and runtime | Backend/frontend images built; isolated PostgreSQL and API healthy, frontend `/login` returned HTTP 200; one-shot migration completed |
| Backup/restore | PostgreSQL 16.16-matched custom backup restored and verified at 1,200 rows / owners 416, 407, 377 |
| GitHub Actions | Not run; no Git metadata or configured remote exists in this workspace |

Coverage for backend business-critical modules is generally strong; budget service (77%) remains below 80%. Backend email transport (19%), connection/seed helpers (67%/70%), and user repository (75%) are lower because operational paths are not comprehensively covered by the fast in-memory suite. Frontend auth and management services are each at **100% statement coverage**, the API client is **90.47%**, and transaction service is **92.85%**. Frontend coverage includes every source file and is reduced by untested dashboard/report/chart/layout areas; overall coverage is **not** close to an 80% target. Forms are **92.3%** statements in aggregate (TransactionForm and BudgetForm are 100%); transaction filters are 82.75%.

## Browser and container scope

The 13 Playwright tests cover registration/verification, login/logout, invalid login, protected routes, session expiration/revocation, password change/reset, empty workspace, financial mutations/recalculation, budgets/overspending, API error recovery, themes, responsive layouts, user isolation, multi-tab behavior, axe checks, and CSP/security headers. They ran on a separate port range with dedicated Mailpit and an isolated PostgreSQL schema. No real email was sent.

Docker validation used `docker-compose.validation.yml`, separate loopback ports (`13000`, `18000`, `11025`, `18025`), and the dedicated `finsight_phase10_validation_pgdata` volume. Health and login smoke checks passed. The project containers/network were stopped afterward; the isolated volume is intentionally retained. The local Docker credential helper is missing, so public image pulls were performed using a temporary empty Docker client config; the user's Docker configuration was not changed. Buildx was not included in that temporary plugin directory, so Compose used its fallback builder and emitted a warning, but both images built successfully and ran.

## Financial accuracy and restore evidence

The restore drill confirmed the same original values on the isolated restored database: 1,200 transactions total, distributed 416/407/377 across the three original owners. The valid retained custom-format backup was made with PostgreSQL 16.16 tools. A separate PostgreSQL 18-generated artifact was incompatible with the active PostgreSQL 16 server and was not used for the successful restore.

Phase 9's measured local Locust baseline remains the latest performance result: 159 requests, zero failures, 5.35 requests/second, median 41 ms, P95 89 ms, P99 280 ms at five concurrent users. It was not rerun in Phase 10. See [performance_report.md](./performance_report.md); these are not production SLO or capacity guarantees.

## Findings and outstanding validation

- Bandit's five low-severity B105 matches are illustrative schema examples in `backend/app/schemas/user.py`, not runtime credentials; all are listed in [security_review.md](./security_review.md), and were not suppressed.
- No full manual penetration test, independent security assessment, cloud deployment, or real SMTP delivery was performed.
- Automated accessibility scans passed the audited pages; manual screen-reader, keyboard-only, and complete WCAG 2.2 AA verification remain required.
- No Lighthouse/device lab run or new Phase 10 load test was performed.
- Production Compose was configuration-validated but not run against production-grade trusted TLS certificates or SMTP.
- GitHub Actions workflows were not executed by GitHub; `actionlint` is unavailable and no Git repository exists.
- The two GitHub workflow files parsed as YAML with PyYAML; this syntax check does not validate GitHub-specific workflow semantics.
- This workspace is not a Git repository; nothing was committed, pushed, or published.

See [deployment_readiness.md](./deployment_readiness.md) for release blockers and [deployment_guide.md](./deployment_guide.md) for local preview and safe container commands.
