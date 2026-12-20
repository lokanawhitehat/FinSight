# Architecture

The local application path is Next.js → versioned FastAPI routers (`/api/v1`) → Pydantic request/response schemas and request dependencies → business services → user-scoped SQLAlchemy repositories → PostgreSQL. The public health routes remain available; financial APIs require a valid session.

The HTTP analytics path loads only the authenticated user's rows from PostgreSQL, cleans them through Pandas, and reuses `backend/app/services/analytics_service.py` and the NumPy/Decimal utilities. CSV is used for reproducible synthetic sample generation and seeding, not as the runtime API source.

## Backend layers

- `backend/app/api/` contains routers, date-filter validation, authentication dependencies, and database-session dependency injection.
- `backend/app/schemas/` defines validated request and response models.
- `backend/app/services/` owns financial calculations, account operations, report assembly, and transactional mutation workflows.
- `backend/app/repositories/` contains SQLAlchemy queries filtered by the authenticated owner.
- `backend/app/models/` and `backend/migrations/` define the persisted user, transaction, budget, session, and rate-limit structures.
- `backend/app/main.py` configures restricted credentialed CORS, request IDs, security headers, structured redacted logs, centralized error responses, Swagger UI, and routes.

Transaction and budget writes validate input, commit successful operations, and roll back database failures. User IDs come only from the validated session, never from client parameters. Budget uniqueness is enforced in the database. Session tokens are random and only their SHA-256 digests are persisted.

The API middleware logs a generated request ID, method, response status, and elapsed request duration in milliseconds. It intentionally excludes request bodies, query values, cookies, CSRF values, credentials, and financial payloads. PostgreSQL connectivity is checked through the database health endpoint. Local test, E2E, and load-test workflows use the disposable `finsight_test` database.

## Authentication design

FinSight uses opaque, database-backed sessions rather than JWTs. This is the simpler fit for a browser-first local application: logout and password-change revocation are immediate, session state is authoritative in PostgreSQL, and no refresh-token rotation endpoint or token claims lifecycle is needed. The trade-off is a database lookup for each authenticated request and the need to operate session storage.

The session token is held in an HTTP-only `SameSite=Lax` cookie; production uses a `Secure` `__Host-` cookie. Unsafe requests require an allowed `Origin` and a session-bound `X-CSRF-Token`. Passwords use Argon2id hashes. Login and registration have generic responses and HMAC-keyed rate limits. No credentials or raw authentication values are logged.

The frontend requests `/api/v1/auth/me` to restore the current profile and CSRF token into in-memory state. TanStack Query caches financial resources only for the current browser session and clears caches on logout or session expiry. Login clears prior account data before setting the new profile; a `BroadcastChannel` notification reloads other tabs after login, logout, or password change so they re-check the shared HTTP-only cookie and cannot retain another account's financial cache. Backend authorization is authoritative; client route guards only improve navigation and prevent private pages from rendering before session verification.

Development and frontend scripts bind to loopback. Production settings require an authentication rate-limit secret, a database password, and explicit HTTPS CORS origins. A passing automated suite is not by itself a production-readiness claim.

## Frontend

The Next.js App Router provides the Dashboard, Transactions, Income, Expenses, Budgets, Reports, Settings, Login, and Registration pages. TanStack Query owns server state and invalidates affected finance resources after confirmed writes. React Hook Form and Zod validate account, transaction, and budget forms. Financial amounts are transported in integer cents. API values render as React text; raw HTML injection is not used.

No email provider is configured, so email verification and password recovery are intentionally unimplemented. No savings-goal model exists; net savings remain an analytics calculation rather than a recorded goal contribution.

Phase 9 validation commands, results, coverage, performance measurements, and security limitations are recorded in [testing_strategy.md](./testing_strategy.md), [test_report.md](./test_report.md), [performance_report.md](./performance_report.md), [security_review.md](./security_review.md), and [deployment_readiness.md](./deployment_readiness.md).
