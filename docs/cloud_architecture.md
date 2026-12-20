# Proposed Azure Cloud Architecture

## Proposed topology

```text
Browser
  ├─ HTTPS app domain → Azure Container Apps (Next.js frontend)
  └─ HTTPS API domain → Azure Container Apps (FastAPI API)
                              ├─ private VNet path + TLS verify-full
                              │   → Azure Database for PostgreSQL Flexible Server
                              ├─ managed identity → Azure Key Vault
                              ├─ managed identity image pull → Azure Container Registry
                              └─ sanitized stdout/telemetry → Azure Monitor / Application Insights
```

Deploy the frontend and API as separate Container Apps in a controlled environment. Use managed HTTPS ingress, explicit custom domains, and TLS 1.2+ at ingress. Because browser calls use cookies, use HTTPS for both origins, configure exact CORS origins, and retain CSRF/Origin validation. Do not store auth credentials in browser storage.

Use Azure Database for PostgreSQL Flexible Server with private networking/private DNS, public access disabled, TLS certificate validation, automated backups/PITR, and a least-privilege database principal. Never expose the database listener to the internet. Use Azure Container Registry for private images and managed identities for pulls. Store application, database, SMTP, and CA material in Key Vault and reference them through Container Apps managed identity/secret references; rotate them without adding values to image layers or CI logs.

Send structured application output to Azure Monitor/Application Insights with low-retention, privacy-reviewed sampling. Do not export request bodies, transaction descriptions/amounts, passwords, email action tokens, cookies, or session identifiers. Configure alerts, retention, budget limits, and incident ownership before onboarding users.

CI should build/test/scan images, push immutable tags to ACR only after approval, deploy to a non-production slot/revision, run health and smoke checks, then require a protected production approval. GitHub-to-Azure access should use OIDC federation with least privilege instead of a stored service-principal password. This pipeline is not enabled.

## Network and security boundaries

- Public edge: only HTTPS app/API ingress; apply rate controls/WAF where the selected design supports it.
- App-to-database: private VNet route, private DNS, TLS `verify-full`, narrowly scoped outbound rules.
- Identity: distinct managed identities for image pull, Key Vault read, and telemetry where practical.
- Data: PostgreSQL at rest encryption, encrypted backups, tested recovery, no synthetic dataset copied to production by default.
- Application: current nonce CSP, security headers, secure cookies, CSRF, user-level authorization, dependency scanning, non-root images.
- Secrets: Key Vault references; never `NEXT_PUBLIC_*`, Docker build args, logs, or repository files for secrets. The public API URL is configuration, not a secret.
- Operations: staged additive migrations, request correlation IDs, minimal log retention, alerts, and an incident/revocation procedure.

## Budgetary estimate (USD, planning only)

The public Azure pricing pages are region-, agreement-, and usage-dependent and currently render some live meter prices dynamically. The following is an order-of-magnitude planning envelope, **not a quote**:

| Component | Low-traffic, single-region assumption | Indicative monthly range |
|---|---|---:|
| Two Container Apps | Consumption plan, scale-to-zero when idle, about 0.5 vCPU/1 GiB per active replica, low request volume | $0–$80 |
| PostgreSQL Flexible Server | Small burstable single-zone SKU, 32–64 GiB storage, short backup retention | $20–$100 |
| Container Registry | Basic tier, a few images, no geo-replication | $5–$15 |
| Key Vault | Standard tier, low secret-operation volume | <$5 |
| Monitor / Application Insights | Low ingestion, sampling and retention caps, within/near included allowance | $0–$30 |
| **Planning envelope** | Single region, no HA, low traffic, excluding taxes/egress/support | **about $25–$230/month** |

Always-on minimum replicas, PostgreSQL high availability, larger storage/IOPS, long backup retention, log ingestion, network egress, WAF/Front Door, and premium registry tiers can raise costs materially. A stable always-on small application plus managed database is more plausibly budgeted toward the middle or upper end. Recalculate using the actual region, SKU, HA/backup plan, expected active replica time, logs, and agreement before provisioning; use an Azure budget alert and a spending cap. Azure Container Apps consumption includes monthly free grants and supports scale-to-zero, but database/registry/storage charges remain.

Lower-cost choices include Container Apps scale-to-zero for non-production, pausing a non-production PostgreSQL server outside work hours, small single-zone burstable database sizing, Basic ACR, limited telemetry retention, and using local Docker for development. Do not remove backups, TLS, isolation, or security controls merely to lower the estimate.

## Pricing references

- [Azure Container Apps pricing](https://azure.microsoft.com/en-us/pricing/details/container-apps/)
- [Azure Database for PostgreSQL Flexible Server pricing](https://azure.microsoft.com/en-us/pricing/details/postgresql/flexible-server/)
- [Azure Container Registry pricing](https://azure.microsoft.com/en-us/pricing/details/container-registry/)
- [Azure Key Vault pricing](https://azure.microsoft.com/en-us/pricing/details/key-vault/)
- [Azure Monitor pricing](https://azure.microsoft.com/en-us/pricing/details/monitor/)
- [Azure Pricing Calculator](https://azure.microsoft.com/en-us/pricing/calculator/)

No paid resources have been provisioned and no cloud pricing calculator estimate has been saved.
