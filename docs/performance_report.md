# Phase 9 Performance Baseline

These measurements were collected during Phase 9 and reused as the available baseline during Phase 10. No new load or capacity benchmark was run as part of Phase 10; the local container smoke test is not a performance result.

## Conditions

Measurements were taken on a local Apple Silicon MacBook Air running macOS with Python 3.11.15 and PostgreSQL 16. The exact CPU core count and memory availability were not recorded. All requests used loopback; the database contained 1,200 reproducible synthetic transactions in the isolated `finsight_test` database.

## API load test

Locust ran five concurrent authenticated users for 30 seconds against dashboard summary/trends, paginated transaction history, budget overview, and database health. A 20ms sampler observed PostgreSQL connection count. Results:

| Metric | Measurement |
|---|---:|
| Requests | 159 |
| Request failures | 0 |
| Throughput | 5.35 requests/second |
| Median response time | 41 ms |
| P95 response time | 89 ms |
| P99 response time | 280 ms |
| Peak application DB connections sampled | 1 |

The configured SQLAlchemy engine uses the default PostgreSQL `QueuePool` (size 5, maximum overflow 10); no pool tuning was applied. The low observed connection count reflects this short, local workload and does not establish a safe production concurrency limit.

## PostgreSQL plan and financial cross-check

`EXPLAIN (ANALYZE, BUFFERS)` for the user-scoped, date-descending transaction page used `ix_transactions_user_date` with a backward index scan. The latest run reported **0.033 ms execution time** and **0.043 ms planning time** on a warm local cache. No query or index change was justified by this small dataset; no before/after optimization claim is made.

Independent PostgreSQL aggregation and Pandas analytics matched exactly for the 416 transactions owned by the synthetic benchmark user: income **7,443,334 cents**, expenses **4,796,788 cents**, and net cash flow **2,646,546 cents**.

## Frontend lab measurement

Playwright measured optimized production Next.js dashboard navigation on loopback after authentication. The latest captured run recorded response start at **4 ms**, DOM content loaded at **15 ms**, and load at **15 ms**. Performance Resource Timing reported **12 JavaScript resources** and **319,470 encoded bytes**. This is a single local observation, sensitive to caching and machine state; it is not a user-facing latency guarantee.

The production build emitted **24 static JavaScript chunks totaling 1,506,214 bytes on disk**. This aggregate is not the route-specific first-load bundle. Lighthouse and real-device profiling were not run.

## Interpretation and follow-up

The current 1,200-row, five-user local benchmark did not show errors, index regressions, or pool saturation, so no database tuning was introduced. Analytics currently load the authenticated user's rows into Pandas; benchmark with substantially larger per-user datasets before claiming scale. Repeat testing with production-like hardware, larger datasets, realistic think times, and longer concurrency ramps before setting capacity targets.
