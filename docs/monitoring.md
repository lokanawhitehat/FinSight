# Monitoring and Observability

## Application signals

The API writes one JSON log event per completed request. It includes UTC timestamp, level, logger, event name, request ID, method, status code, and elapsed milliseconds. `X-Request-ID` is returned to callers and `Server-Timing: app;dur=...` exposes the app request duration. The formatter allow-lists fields; it does not serialize request bodies, query values, cookies, passwords, CSRF/session tokens, or financial amounts.

- `GET /api/v1/health`: process liveness.
- `GET /api/v1/health/database`: database connectivity/readiness and server version.
- Container health checks monitor the API and frontend.
- Database and application failures are returned in the existing safe API error schema with a request ID.
- Email transport exceptions are logged with a safe event/error class only; message body and recipient are not logged.

These are request logs and health probes, not a Prometheus-compatible metrics exporter. Use the hosting platform's request telemetry and Azure Monitor/Application Insights aggregation for latency histograms, availability, error rates, and database health. Set log sampling, ingestion caps, short retention, and alerts before routing personal finance workloads.

## Suggested alerts

- API/backend unhealthy for more than two consecutive probes.
- Database connection failures, exhausted pool, or elevated query latency.
- Increased 5xx/429 responses or authentication throttling.
- API P95/P99 above an agreed SLO over a rolling window.
- Failed migration job, backup job, or restore verification.
- Unexpected authentication/session revocation volume.
- Log ingestion near budget limits.

Alerts should carry the request ID and service context, not payloads or credentials. Route security alerts only to an authorized on-call channel.

## Incident handling

1. Record incident start, affected deployment, request IDs, and observed scope.
2. Preserve sanitized logs and database audit/health evidence.
3. Revoke affected sessions or rotate a compromised credential through the secret manager.
4. Stop rollout or roll back the application image; do not perform a blind database downgrade.
5. Restore only from a verified backup and an explicitly approved recovery plan.
6. Document impact, remediation, and follow-up controls without copying financial records into tickets.

No external monitoring provider, alert route, on-call rotation, or incident-response service has been configured.
