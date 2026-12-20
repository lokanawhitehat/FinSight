# FinSight Deployment Guide

## Status and scope

This guide prepares repeatable local container validation and a production-shaped Compose configuration. No GitHub publication, paid resource provisioning, or public deployment has been performed. Do not treat the Compose file as a substitute for an externally managed HTTPS ingress, independent review, or a tested recovery plan.

The production-oriented stack lives in `docker-compose.production.yml`; it uses a separate `finsight_production_pgdata` volume. The existing development Compose volume `pgdata` and the user's running `finsight-db-1` container are out of scope. Never use `docker compose down -v`, `docker volume rm`, or migration commands against the primary `finsight` database as part of local validation.

## Local isolated container validation

Use the ignored root `.env` file and configure two **separate synthetic test-only** values:

- `PHASE10_VALIDATION_DB_PASSWORD`
- `PHASE10_VALIDATION_AUTH_SECRET` (at least 32 characters)

Set them locally without echoing or placing them in shell history. Keep `.env` owner-readable only. Then:

```bash
docker compose --project-name finsight-phase10 -f docker-compose.validation.yml config --quiet
docker compose --project-name finsight-phase10 -f docker-compose.validation.yml up --build -d
docker compose --project-name finsight-phase10 -f docker-compose.validation.yml ps
curl --fail http://127.0.0.1:18000/api/v1/health
curl --fail http://127.0.0.1:13000/login
```

The validation stack has its own persistent volume named `finsight_phase10_validation_pgdata`, its own empty database, and its own loopback-only ports. The database is on an internal network and has no host-published port. Mailpit is local-only on ports 11025/18025. It does not import, seed, or migrate the original database. The one-shot `migrate` service must succeed before the backend starts.

Stop only this project when finished; this intentionally retains its isolated data volume:

```bash
docker compose --project-name finsight-phase10 -f docker-compose.validation.yml down
```

Do not append `-v`. If the ports are occupied, inspect ownership and choose another isolated Compose configuration rather than stopping unrelated processes.

### Phase 10 local validation result

The production Compose manifest passed `docker compose config --quiet` with synthetic placeholder values. The separate validation stack built both images, completed its migration service, reported healthy PostgreSQL and API containers, returned `{"status":"ok","service":"finsight-api"}` from the API health endpoint, and returned HTTP 200 from the frontend login page. Backend and frontend images ran as `finsight` and `nextjs`, respectively. The validation project containers and networks were stopped; its dedicated volume remains present. The original `finsight_pgdata` volume and running database were left untouched.

The local Docker credential helper configured on this machine was unavailable. Public images were pulled anonymously using a temporary Docker config, without editing the user's Docker configuration. That temporary config did not expose the Buildx plugin, so Compose used its fallback builder and warned that Buildx was unavailable; the builds and runtime checks nevertheless succeeded. GitHub CI configures Buildx separately. This local smoke test does not prove production TLS, SMTP, cloud networking, or GitHub Actions execution.

## Production environment and secrets

Copy `.env.production.example` to an ignored `.env.production` file and replace every placeholder using a secret manager or a secure local editor. Do not pass real credentials as command-line arguments, commit them, paste them into chat, or print them. Set file permissions to owner-only. Generate a strong unique `AUTH_RATE_LIMIT_SECRET` (minimum 32 characters) and `POSTGRES_PASSWORD` (minimum 16 characters); use unique SMTP credentials.

For the self-hosted Compose PostgreSQL service, provide a database certificate whose SAN includes `DNS:db`, plus its private key. The local self-signed certificate can be generated with OpenSSL for **isolated local testing only**:

```bash
mkdir -p .local-secrets/postgres
openssl req -x509 -nodes -days 365 -newkey rsa:3072 \
  -keyout .local-secrets/postgres/server.key \
  -out .local-secrets/postgres/server.crt \
  -subj "/CN=db" -addext "subjectAltName=DNS:db"
chmod 600 .local-secrets/postgres/server.key
chmod 644 .local-secrets/postgres/server.crt
```

The paths are ignored by Git. The Compose `tls-init` service copies the certificate and key into its separate TLS volume with PostgreSQL-compatible permissions. PostgreSQL TLS uses `verify-full` and the trusted certificate path. Replace this locally generated certificate with an appropriately issued and rotated certificate before operating any self-hosted production database.

`docker-compose.production.yml` expects explicit HTTPS CORS origins, HTTPS email links, SMTP with STARTTLS, a secure session secret, a PostgreSQL password, and a trusted PostgreSQL CA file. The frontend build requires an HTTPS public API URL. For Azure Database for PostgreSQL, use the Azure-managed server, its CA bundle, private networking, and `verify-full`; do not expose PostgreSQL publicly.

## Migrations and release procedure

The Compose stack runs a one-shot `alembic upgrade head` service before starting the API. Before any real production migration:

1. Confirm the target database, current Alembic revision, and backup timestamp.
2. Take and verify a restorable backup.
3. Review the migration for lock duration, compatibility, and data transformations.
4. Apply to a staging copy and validate old/new application compatibility.
5. Apply the forward migration during a planned release, then check health and representative records.
6. Prefer a forward corrective migration over an unreviewed downgrade. Keep the prior image available for application rollback.

The email/recovery migration is additive, but has **not** been applied to the user's primary database. The current production-shaped Compose service points only to its own newly initialized named volume.

## HTTPS ingress and cookies

The Compose containers do not expose public host ports. Put the frontend behind an HTTPS ingress (Azure Container Apps managed ingress or another reviewed TLS terminator). Route the API through HTTPS as well, configure the exact frontend origin in `CORS_ORIGINS`, and set the browser's API URL to that HTTPS origin. The application rejects non-HTTPS production CORS/email URLs, requires verified PostgreSQL TLS, emits HSTS, and marks the session cookie `Secure`, `HttpOnly`, `SameSite=Lax`, and `__Host-` prefixed.

## Health and rollback

- Process liveness: `GET /api/v1/health`.
- Database readiness: `GET /api/v1/health/database`.
- Frontend container health: `GET /login`.
- Application/API images run as non-root users and have container health checks.
- Do not publish registry images or deploy until the deployment workflow is explicitly approved and configured.

See [backup_recovery.md](./backup_recovery.md), [security_review.md](./security_review.md), and [deployment_readiness.md](./deployment_readiness.md).
