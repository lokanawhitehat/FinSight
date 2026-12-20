"""Read-only local FinSight API workload for isolated performance testing."""

import os

from locust import HttpUser, between, task


class FinanceReadUser(HttpUser):
    wait_time = between(0.5, 1.25)

    def on_start(self) -> None:
        self.client.headers.update({"Origin": "http://127.0.0.1:3000"})
        response = self.client.post(
            "/api/v1/auth/login",
            json={
                "email": os.environ["FINSIGHT_LOAD_TEST_EMAIL"],
                "password": os.environ["FINSIGHT_LOAD_TEST_PASSWORD"],
            },
            name="/api/v1/auth/login",
        )
        if response.status_code != 200:
            self.environment.runner.quit()
            raise RuntimeError(
                f"Load-test login returned HTTP {response.status_code}."
            )

    @task(4)
    def dashboard_summary(self) -> None:
        self.client.get("/api/v1/dashboard/summary", name="dashboard summary")

    @task(3)
    def dashboard_trends(self) -> None:
        self.client.get("/api/v1/dashboard/trends", name="dashboard trends")

    @task(3)
    def transaction_history(self) -> None:
        self.client.get(
            "/api/v1/transactions?page=1&page_size=25",
            name="transaction history",
        )

    @task(2)
    def budget_overview(self) -> None:
        self.client.get("/api/v1/budgets/overview", name="budget overview")

    @task(1)
    def database_health(self) -> None:
        self.client.get("/api/v1/health/database", name="database health")
