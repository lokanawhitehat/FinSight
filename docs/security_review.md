# FinSight Security Review

## Phase 10 scope

This is a local review of the FinSight code and synthetic test environment. No public target, production environment, or external infrastructure was tested. Automated checks and local tests are not a penetration test or a production-readiness certification.

## Implemented controls

- Server-side opaque sessions, Argon2id password hashes, account-specific ownership checks, generic login and email-action responses, authentication rate limiting, session revocation, and CSRF/Origin enforcement.
- Email verification and password recovery use expiring, single-use random tokens; the database stores only SHA-256 token hashes. Password reset revokes active sessions. SMTP settings are configurable, errors are sanitized, and local browser tests use Mailpit rather than sending real email.
- Production settings require a 32-character authentication rate-limit secret, a 16-character database password, explicit HTTPS CORS origins, HTTPS email links, SMTP STARTTLS credentials, a bounded session lifetime, PostgreSQL `verify-full` TLS, and an explicit trusted CA path.
- Production browser sessions use a `Secure`, `HttpOnly`, `SameSite=Lax`, `__Host-` cookie. HTTP ingress must be terminated at a trusted HTTPS edge.
- Next.js emits a per-request nonce CSP; API responses use a restrictive JSON-safe CSP. Both layers set framing, MIME-sniffing, referrer, cross-origin opener, permissions, and cache-control headers. HSTS is enabled for production.
- Backend/frontend container images are multi-stage and run as non-root. Production Compose keeps PostgreSQL on an internal-only network and defines a separate persistent volume.
- Database access uses SQLAlchemy parameter binding. Request logs are structured and allow-list safe fields; credentials, cookies, tokens, transaction descriptions, and amounts are not serialized.

## Bandit review: five B105 results

Bandit currently reports five **low severity, medium confidence** `B105` matches in `backend/app/schemas/user.py`. They are OpenAPI example placeholders, not actual defaults or credentials:

1. Line 17: `<12-128 character passphrase>` under `UserRegistration.password`.
2. Line 43: `<account passphrase>` under `UserLogin.password`.
3. Line 92: `<current passphrase>` under `PasswordChange.current_password`.
4. Line 93: `<new 12-128 character passphrase>` under `PasswordChange.new_password`.
5. Line 130: `<session-bound token>` under `AuthSessionResponse.csrf_token`.

The examples are illustrative schema values. They are not used in runtime authentication, committed secrets, or working account credentials. Findings remain visible in the Bandit report rather than being suppressed. No medium/high Bandit findings were present in the recorded scan.

## Phase 10 validation results

- Backend regression: **59 passed**, 88% total coverage; isolated PostgreSQL integration/API/authentication: **41 passed**.
- Playwright: **13 passed**, including registration/email verification, password reset and session revocation, cross-user isolation, and CSP/security headers.
- `pip-audit` reported no known vulnerabilities in runtime or development dependencies; `npm audit --audit-level=low` reported zero vulnerabilities.
- Bandit scanned 4,825 lines. It found **0 medium/high** issues and five low-severity, medium-confidence B105 matches on documentation/example placeholders in `backend/app/schemas/user.py`; these were reviewed individually and not suppressed.
- `docker compose config --quiet` passed for the production Compose manifest with synthetic values. The separate local validation stack built and passed PostgreSQL/API health and frontend login checks.
- The main database remained at migration `0002_authentication` with 1,200 original transactions and owner counts 416/407/377. Email migration `0003` remains unapplied there.
- No GitHub workflow was run; this workspace has no Git metadata or remote. No cloud resources were provisioned or deployment performed.

These are local automated results only, not a penetration test or production-readiness certification. Full coverage, benchmark context, and untested areas are in [test_report.md](./test_report.md).

## Remaining security work / deployment blockers

- Configure a real SMTP provider, domain ownership, SPF/DKIM/DMARC, delivery monitoring, and credential rotation before public account registration. No real email is sent in local tests.
- Replace self-signed local database TLS material with a managed database and trusted CA or an appropriately issued certificate. No Key Vault, managed identity, public ingress, or TLS termination has been provisioned.
- Independently review the CSP in a deployed Next.js environment and complete manual keyboard/screen-reader testing, penetration testing, threat modeling, and operational incident drills.
- Run dependency audits against the final lockfiles/images and address any new advisories. Do not waive high-severity findings for CI convenience.
- Validate backup restoration, session cleanup, secret rotation, rate-limit behavior under load, and database failure behavior in a protected staging environment.

See [deployment_readiness.md](./deployment_readiness.md), [deployment_guide.md](./deployment_guide.md), and [cloud_architecture.md](./cloud_architecture.md).
