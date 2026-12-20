# Database Design

The PostgreSQL schema is managed by Alembic. Revision `0002_authentication` extends the existing schema without moving or deleting financial records.

## Tables

- `users`: stable user ID, nullable email/password hash/display name for compatibility with the synthetic legacy users, and creation timestamp. New registered accounts always have a normalized email and an Argon2id password hash. A unique expression index on `lower(email)` prevents case-variant duplicates while allowing multiple legacy `NULL` values.
- `transactions`: transaction ID, user foreign key, date, type, category, subcategory, description, integer cents, payment method, currency, status, and creation timestamp.
- `budgets`: user foreign key, expense category, non-negative integer cents, and month start date.
- `user_sessions`: SHA-256 digest of the opaque session token (never the bearer token), owning user, session-bound CSRF token, creation/expiry timestamps, and optional revocation timestamp. Deleting a user cascades to sessions. An index supports user/expiry cleanup.
- `auth_attempts`: rate-limit action and HMAC-derived email/IP identifiers with timestamp. Raw email and IP values are not stored in these rows. Composite indexes support window-count queries.

Transactions, budgets, and sessions reference users with `ON DELETE CASCADE`. Transaction constraints enforce supported type/status/category combinations, positive amounts, and uppercase three-letter currency codes. Indexes support per-user date, type/date, category, and budget-period queries. A unique constraint allows one budget per user, category, and month.

## User isolation and legacy data

Every transaction and budget repository operation requires an authenticated `user_id` derived from the validated session. Resource queries filter by both resource ID and that owner; clients cannot choose ownership by sending a user ID. Analytics load only the session owner's transactions. A single analytics input must use one currency because conversion is not implemented.

The 1,200 synthetic transactions remain assigned to their original legacy owners. Migration `0002_authentication` adds nullable credential fields but does not assign credentials or transfer those records. Newly registered accounts receive new IDs and start with empty transaction and budget collections. There are no hardcoded demo credentials.

## Sessions and account security

The browser receives an opaque random session token in an HTTP-only cookie; PostgreSQL stores only the token's SHA-256 digest. Sessions have a fixed expiry, are revoked on logout, and all prior sessions are revoked when a password changes. A new session is issued after a password change. The session-bound CSRF token is returned by the current-profile endpoint and required in `X-CSRF-Token` for unsafe authenticated requests.

Authentication attempt identifiers are HMACs made with `AUTH_RATE_LIMIT_SECRET`, which must be configured locally and is mandatory in production. Old attempt rows and expired/revoked sessions are cleaned during authentication activity. Passwords are never stored in plaintext.

## Seed data and tests

The sample seeder inserts synthetic users and transactions with conflict-ignore semantics keyed by stable IDs, so rerunning it does not duplicate records. The tracked CSV is synthetic only.

Run PostgreSQL integration tests from the project root with `cd backend && .venv/bin/python ../scripts/run_postgres_tests.py`. The runner creates a dedicated `finsight_test` database only if absent and refuses to use it if it already contains tables. Tests operate only on that isolated database; they do not run against or truncate the seeded `finsight` database.

The Playwright and performance runners also target only `finsight_test`; they validate recognized Alembic revisions and known application tables before resetting it, and clean it after completion. The performance run seeds the checked-in synthetic CSV and uses a temporary test account. It is not permitted to point these runners at `finsight`.

The Phase 9 local plan check on 1,200 synthetic transactions used the existing `ix_transactions_user_date` index for a user-scoped, date-descending page query. No schema/index change was justified by this small local workload. A five-user run sampled at most one application connection concurrently; SQLAlchemy's default PostgreSQL `QueuePool` configuration remains unchanged. These observations are local test results, not capacity guarantees. See [performance_report.md](./performance_report.md).

PostgreSQL runs through Compose on host port `5433` (container port `5432`) so an existing host PostgreSQL service on `5432` is left untouched. Set `POSTGRES_PASSWORD` and `AUTH_RATE_LIMIT_SECRET` in the ignored project-root `.env`; keep the file owner-readable only and never commit or share the values. Apply `alembic upgrade head` before seeding or starting the backend.

API request, session, and response behavior is documented in [api_documentation.md](./api_documentation.md).
