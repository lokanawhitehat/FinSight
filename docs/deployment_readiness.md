# Deployment Readiness

## Assessment

**Not ready for public deployment.** Phase 10 prepares container, security, CI, backup, monitoring, and Azure architecture artifacts, but this report does not authorize or perform a public deployment. Passing tests alone is not evidence of production readiness.

## Deployment safeguards

- There is no Git repository metadata, GitHub remote, public repository, cloud subscription change, paid resource, or public deployment in this work.
- The user's running database container, main `finsight_pgdata` volume, seeded records, and local services were not used by the Phase 10 validation Compose stack.
- Production-shaped Compose uses a distinct `finsight_production_pgdata` volume, an internal database network, non-root images, health checks, and a one-shot migration service. Its local TLS certificate is self-signed and not suitable as a public trust anchor.
- `.github/workflows/deploy-template.yml` is deliberately disabled and contains no deployment credentials or deployment action.
- The additive email verification/recovery migration has not been applied to the user's primary database. The main database remains an explicit pre-deployment change requiring a verified backup and an approved maintenance window.
- The isolated validation stack built and passed API/database/frontend health checks; it was stopped without deleting its dedicated `finsight_phase10_validation_pgdata` volume.

## Blockers before public deployment

1. Configure Azure/production managed identity, Key Vault references, private PostgreSQL networking, managed TLS, HTTPS ingress/custom domains, exact CORS origins, SMTP delivery, secret rotation, and alert routes.
2. Before applying migration `0003_email_verification_recovery` to the primary database, take a separately verified backup, obtain explicit approval, schedule maintenance, and re-check revision plus all original owner counts.
3. Replace local self-signed PostgreSQL TLS material with a trusted managed service/CA and prove `verify-full` connectivity in the target environment.
4. Conduct independent security review, manual accessibility testing, recovery/incident exercises, and production-scale performance/load evaluation.
5. Agree on RPO/RTO, retention, data residency, support/on-call ownership, cost ceilings, and operations.
6. Run GitHub-hosted CI after repository initialization and approval; review protected branch/environment and OIDC permissions before enabling any deployment workflow.

## Local preview

Existing development services remain loopback-only: frontend at `http://127.0.0.1:3000`, backend at `http://127.0.0.1:8000`, and PostgreSQL at `127.0.0.1:5433`. The isolated container validation stack uses `http://127.0.0.1:13000` and `http://127.0.0.1:18000`, with a separate persistent volume; see [deployment_guide.md](./deployment_guide.md). Do not expose development or validation services publicly.

Local results: backend **59 passed / 88% coverage**, PostgreSQL integration **41 passed**, frontend **44 passed / 52.23% line coverage**, and Playwright **13 passed**. Dependency audits and medium/high Bandit checks passed. See [test_report.md](./test_report.md) for exact scope and gaps, [ci_cd_pipeline.md](./ci_cd_pipeline.md) for the inactive deployment template, and [backup_recovery.md](./backup_recovery.md) for the successful isolated restore evidence.
