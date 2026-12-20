# CI/CD Pipeline

## Active CI

`.github/workflows/ci.yml` is a validation workflow for pushes and pull requests. It has read-only repository permissions and does not publish images or deploy. It runs:

- Backend unit tests and coverage in Python 3.11.
- PostgreSQL integration/API/authentication tests against a job-local PostgreSQL service.
- `pip-audit` for runtime and development requirements.
- Bandit static scanning; the JSON report is retained as a workflow artifact, and medium/high findings fail the job.
- Frontend Vitest coverage, TypeScript, ESLint, npm audit, and a production build.
- Playwright browser tests using a job-local PostgreSQL service and a disposable Mailpit Compose project.
- Backend and frontend Docker image builds with no push.

The credentials in the workflow are explicitly test-only values for disposable CI services; they are not production credentials. Secrets for real environments must never be added to workflow source.

## Deployment template

`.github/workflows/deploy-template.yml` is deliberately disabled with a false job condition. It contains no cloud login, image push, infrastructure provisioning, or deployment steps. No GitHub repository or OIDC trust relationship has been created.

Before enabling any release pipeline, require explicit approval, protected branches/environments, least-privilege OIDC federation, immutable image digests, dependency/SBOM scanning, signed provenance, staging approval, backup confirmation, and a documented rollback owner. Configure Azure permissions and production secrets in GitHub/Azure secret-management systems—not in YAML.

## Local equivalents

```bash
cd backend
.venv/bin/python -m pytest -q --cov=app --cov-report=term-missing
.venv/bin/python ../scripts/run_postgres_tests.py
cd ../frontend
npm ci
npm run test:coverage
npm run typecheck
npm run lint
npm run build
npm audit --audit-level=low
cd ..
backend/.venv/bin/pip-audit -r backend/requirements.txt
backend/.venv/bin/pip-audit -r backend/requirements-dev.txt
backend/.venv/bin/bandit -ll -r backend/app
backend/.venv/bin/python scripts/run_e2e_tests.py
```

These are local equivalents, not evidence that the GitHub-hosted workflow ran. This workspace has no Git repository metadata or configured remote, and `actionlint` is unavailable; workflow execution and GitHub-side validation therefore remain outstanding. Local Docker image builds and the isolated Compose smoke test passed.

The E2E runner uses isolated test services and a separate Next.js output directory so it does not overwrite the active frontend preview's `.next` directory.
