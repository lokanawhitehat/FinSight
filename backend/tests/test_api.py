from datetime import date
import logging

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy.orm import Session

import app.api.dependencies as dependencies
from app.core.config import Settings
from app.models import Budget, Transaction


def test_legacy_and_versioned_health(
    api_client: TestClient,
    database_session: Session,
) -> None:
    assert api_client.get("/health").json() == {"status": "ok"}
    health = api_client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "service": "finsight-api"}
    database_health = api_client.get("/api/v1/health/database")
    assert database_health.status_code == 200
    expected_database = database_session.get_bind().dialect.name
    assert database_health.json()["database"] == expected_database


def test_api_responses_include_defense_in_depth_security_headers(
    api_client: TestClient,
) -> None:
    response = api_client.get("/api/v1/health")
    assert response.headers["Content-Security-Policy"] == (
        "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
    )
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Cross-Origin-Opener-Policy"] == "same-origin"
    assert response.headers["X-Permitted-Cross-Domain-Policies"] == "none"
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["Server-Timing"].startswith("app;dur=")


def test_request_log_contains_duration_and_excludes_query_values(
    api_client: TestClient,
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.INFO, logger="finsight.api"):
        response = api_client.get(
            "/api/v1/health",
            params={"private": "synthetic-sensitive-value"},
        )

    assert response.status_code == 200
    record = next(
        record
        for record in caplog.records
        if record.name == "finsight.api"
        and record.getMessage() == "http_request_completed"
    )
    assert record.duration_ms >= 0
    assert record.request_id == response.headers["X-Request-ID"]
    assert "synthetic-sensitive-value" not in record.getMessage()
    assert "private" not in record.__dict__


def test_dashboard_summary_and_category_breakdown_are_authenticated_user_scoped(
    api_client: TestClient,
) -> None:
    summary = api_client.get("/api/v1/dashboard/summary?user_id=other")
    assert summary.status_code == 200
    assert summary.json()["total_income_cents"] == 100_000
    assert summary.json()["total_expenses_cents"] == 25_000
    assert summary.json()["net_savings_cents"] == 75_000
    assert summary.json()["transaction_count"] == 2

    breakdown = api_client.get("/api/v1/expenses/breakdown")
    assert breakdown.status_code == 200
    assert breakdown.json()["total_cents"] == 25_000
    assert breakdown.json()["items"][0]["category"] == "Groceries"


def test_analytics_routes_apply_transaction_type_and_category_filters(
    api_client: TestClient,
) -> None:
    params = {
        "start_date": "2025-01-01",
        "end_date": "2025-01-31",
        "transaction_type": "expense",
        "category": "Groceries",
    }

    summary = api_client.get("/api/v1/dashboard/summary", params=params)
    assert summary.status_code == 200
    assert summary.json()["total_income_cents"] == 0
    assert summary.json()["total_expenses_cents"] == 25_000
    assert summary.json()["transaction_count"] == 1
    assert summary.json()["highest_spending_category"] == "Groceries"

    trends = api_client.get("/api/v1/dashboard/trends", params=params)
    assert trends.status_code == 200
    assert trends.json()["items"][0]["income_cents"] == 0
    assert trends.json()["items"][0]["expenses_cents"] == 25_000

    breakdown = api_client.get(
        "/api/v1/dashboard/categories",
        params={"type": "expense", **params},
    )
    assert breakdown.status_code == 200
    assert breakdown.json()["items"][0]["category"] == "Groceries"

    income = api_client.get(
        "/api/v1/income/breakdown",
        params={"transaction_type": "expense"},
    )
    assert income.status_code == 200
    assert income.json()["total_cents"] == 0


def test_transaction_filters_pagination_and_private_detail(
    api_client: TestClient,
) -> None:
    response = api_client.get(
        "/api/v1/transactions",
        params={
            "type": "expense",
            "min_amount_cents": 20_000,
            "sort_by": "amount_cents",
            "page": 1,
            "page_size": 1,
        },
    )
    assert response.status_code == 200
    assert response.json()["total_items"] == 1
    assert response.json()["items"][0]["transaction_id"] == "demo-expense"
    assert response.headers["x-total-count"] == "1"

    assert api_client.get("/api/v1/transactions/other-income").status_code == 404
    assert api_client.get("/api/v1/transactions/demo-income").status_code == 200

    first_page = api_client.get(
        "/api/v1/transactions",
        params={"sort_by": "transaction_date", "sort_order": "asc", "page_size": 1},
    )
    second_page = api_client.get(
        "/api/v1/transactions",
        params={
            "sort_by": "transaction_date",
            "sort_order": "asc",
            "page": 2,
            "page_size": 1,
        },
    )
    assert first_page.json()["total_pages"] == 2
    assert first_page.json()["items"][0]["transaction_id"] == "demo-income"
    assert second_page.json()["items"][0]["transaction_id"] == "demo-expense"

    month_search = api_client.get(
        "/api/v1/transactions",
        params={"month": 1, "year": 2025, "search": "Weekly"},
    )
    assert month_search.status_code == 200
    assert month_search.json()["total_items"] == 1
    assert month_search.json()["items"][0]["transaction_id"] == "demo-expense"


def test_development_cors_is_restricted_to_local_frontend(
    api_client: TestClient,
) -> None:
    allowed = api_client.options(
        "/api/v1/transactions",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "POST" in allowed.headers["access-control-allow-methods"]

    disallowed = api_client.options(
        "/api/v1/dashboard/summary",
        headers={
            "Origin": "https://example.invalid",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert "access-control-allow-origin" not in disallowed.headers


def test_transaction_api_crud_validation_and_dashboard_recalculation(
    api_client: TestClient,
) -> None:
    initial = api_client.get("/api/v1/dashboard/summary").json()
    created_response = api_client.post(
        "/api/v1/transactions",
        json={
            "transaction_date": "2025-01-20",
            "transaction_type": "expense",
            "category": "Groceries",
            "description": "Phase 7 test purchase",
            "amount_cents": 7_000,
        },
    )
    assert created_response.status_code == 201
    created = created_response.json()
    transaction_id = created["transaction_id"]
    assert transaction_id.startswith("txn-")
    assert created["transaction_status"] == "completed"
    assert created["amount_cents"] == 7_000

    after_create = api_client.get("/api/v1/dashboard/summary").json()
    assert after_create["transaction_count"] == initial["transaction_count"] + 1
    assert after_create["total_expenses_cents"] == initial["total_expenses_cents"] + 7_000
    assert api_client.get(f"/api/v1/transactions/{transaction_id}").status_code == 200
    assert api_client.get("/api/v1/transactions/other-income").status_code == 404

    invalid_type_category = api_client.patch(
        f"/api/v1/transactions/{transaction_id}",
        json={"transaction_type": "income", "category": "Groceries"},
    )
    assert invalid_type_category.status_code == 422
    assert invalid_type_category.json()["error"]["code"] == "validation_error"
    invalid_user_scope = api_client.patch(
        f"/api/v1/transactions/{transaction_id}",
        json={"user_id": "other"},
    )
    assert invalid_user_scope.status_code == 422

    updated_response = api_client.patch(
        f"/api/v1/transactions/{transaction_id}",
        json={"amount_cents": 9_000, "description": "Updated test purchase"},
    )
    assert updated_response.status_code == 200
    assert updated_response.json()["amount_cents"] == 9_000
    after_update = api_client.get("/api/v1/dashboard/summary").json()
    assert after_update["total_expenses_cents"] == initial["total_expenses_cents"] + 9_000

    deleted_response = api_client.delete(f"/api/v1/transactions/{transaction_id}")
    assert deleted_response.status_code == 204
    assert api_client.get(f"/api/v1/transactions/{transaction_id}").status_code == 404
    after_delete = api_client.get("/api/v1/dashboard/summary").json()
    assert after_delete["transaction_count"] == initial["transaction_count"]
    assert after_delete["total_expenses_cents"] == initial["total_expenses_cents"]
    assert api_client.delete(f"/api/v1/transactions/{transaction_id}").status_code == 404


def test_budget_api_crud_validation_isolation_and_utilization(
    api_client: TestClient,
    database_session: Session,
) -> None:
    other_user_budget = Budget(
        user_id="other",
        category="Housing",
        amount_cents=100_000,
        period_start=date(2025, 1, 1),
    )
    database_session.add(other_user_budget)
    database_session.commit()

    created_response = api_client.post(
        "/api/v1/budgets",
        json={
            "category": "Groceries",
            "amount_cents": 20_000,
            "period_start": "2025-01-01",
        },
    )
    assert created_response.status_code == 201
    created = created_response.json()
    budget_id = created["budget_id"]
    assert created["amount_cents"] == 20_000

    listed = api_client.get("/api/v1/budgets?month=1&year=2025")
    assert listed.status_code == 200
    assert len(listed.json()["items"]) == 1
    assert api_client.get(f"/api/v1/budgets/{budget_id}").status_code == 200
    assert api_client.get("/api/v1/budgets/9999").status_code == 404
    assert (
        api_client.get(f"/api/v1/budgets/{other_user_budget.budget_id}").status_code
        == 404
    )
    assert api_client.delete(
        f"/api/v1/budgets/{other_user_budget.budget_id}"
    ).status_code == 404
    assert database_session.get(Budget, other_user_budget.budget_id) is not None

    overview = api_client.get(
        "/api/v1/budgets/overview",
        params={"month": 1, "year": 2025},
    ).json()
    assert overview["items"][0]["spent_cents"] == 25_000
    assert overview["items"][0]["remaining_cents"] == -5_000
    assert overview["items"][0]["is_overspent"] is True
    assert overview["items"][0]["utilization_percent"] == "125.00"

    duplicate = api_client.post(
        "/api/v1/budgets",
        json={
            "category": "Groceries",
            "amount_cents": 30_000,
            "period_start": "2025-01-01",
        },
    )
    assert duplicate.status_code == 409
    assert len(api_client.get("/api/v1/budgets?month=1&year=2025").json()["items"]) == 1

    updated = api_client.patch(
        f"/api/v1/budgets/{budget_id}",
        json={"amount_cents": 30_000},
    )
    assert updated.status_code == 200
    assert updated.json()["amount_cents"] == 30_000
    assert api_client.patch(
        f"/api/v1/budgets/{budget_id}",
        json={"period_start": "2025-01-12"},
    ).status_code == 422
    assert api_client.get("/api/v1/budgets?month=1").status_code == 422
    assert api_client.post(
        "/api/v1/budgets",
        json={
            "category": "Groceries",
            "amount_cents": -1,
            "period_start": "2025-02-01",
        },
    ).status_code == 422
    assert api_client.post(
        "/api/v1/budgets",
        json={
            "user_id": "other",
            "category": "Groceries",
            "amount_cents": 10_000,
            "period_start": "2025-02-01",
        },
    ).status_code == 422

    assert api_client.delete(f"/api/v1/budgets/{budget_id}").status_code == 204
    assert api_client.get(f"/api/v1/budgets/{budget_id}").status_code == 404
    assert api_client.delete(f"/api/v1/budgets/{budget_id}").status_code == 404
    assert api_client.get(
        "/api/v1/budgets?month=1&year=2025"
    ).json()["items"] == []


@pytest.mark.parametrize(
    ("params", "error_code"),
    [
        ({"month": 1}, "invalid_date_filter"),
        (
            {"start_date": "2025-02-01", "end_date": "2025-01-01"},
            "invalid_date_range",
        ),
        (
            {"min_amount_cents": 10, "max_amount_cents": 1},
            "invalid_amount_range",
        ),
        ({"page_size": 101}, "validation_error"),
    ],
)
def test_invalid_query_parameters_use_standard_error_shape(
    api_client: TestClient,
    params: dict[str, int | str],
    error_code: str,
) -> None:
    response = api_client.get("/api/v1/transactions", params=params)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == error_code
    assert response.headers["x-request-id"]


def test_empty_summary_and_budget_overview_return_no_fabricated_records(
    api_client: TestClient,
    database_session: Session,
) -> None:
    summary = api_client.get(
        "/api/v1/dashboard/summary",
        params={"start_date": "2026-01-01", "end_date": "2026-01-31"},
    )
    assert summary.status_code == 200
    assert summary.json()["total_income_cents"] == 0
    assert summary.json()["transaction_count"] == 0

    budgets = api_client.get(
        "/api/v1/budgets/overview",
        params={"month": 1, "year": 2025},
    )
    assert budgets.status_code == 200
    assert budgets.json()["items"] == []
    assert budgets.json()["total_budget_cents"] == 0

    database_session.add(
        Budget(
            user_id="demo",
            category="Groceries",
            amount_cents=30_000,
            period_start=date(2025, 1, 1),
        )
    )
    database_session.commit()
    persisted_budget = api_client.get(
        "/api/v1/budgets/overview",
        params={"month": 1, "year": 2025},
    )
    assert persisted_budget.status_code == 200
    assert persisted_budget.json()["total_budget_cents"] == 30_000
    assert persisted_budget.json()["total_spent_cents"] == 25_000
    assert persisted_budget.json()["items"][0]["utilization_percent"] == "83.33"


def test_income_trends_cash_flow_savings_and_report_routes(
    api_client: TestClient,
) -> None:
    income = api_client.get("/api/v1/income/breakdown")
    assert income.status_code == 200
    assert income.json()["total_cents"] == 100_000

    trends = api_client.get("/api/v1/dashboard/trends?metric=income")
    assert trends.status_code == 200
    assert trends.json()["items"][0]["income_cents"] == 100_000
    assert trends.json()["items"][0]["growth_percent"] is None

    cash_flow = api_client.get("/api/v1/dashboard/cash-flow")
    assert cash_flow.status_code == 200
    assert cash_flow.json()["net_cash_flow_cents"] == 75_000

    savings = api_client.get("/api/v1/dashboard/savings")
    assert savings.status_code == 200
    assert savings.json()["total_savings_cents"] == 75_000

    report = api_client.get("/api/v1/reports/summary")
    assert report.status_code == 200
    assert report.json()["transaction_count"] == 2
    assert report.json()["generated_at"]

def test_financial_api_has_no_implicit_production_demo_access(
    api_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    api_client.cookies.clear()
    monkeypatch.setattr(
        dependencies,
        "get_settings",
        lambda: Settings(
            app_environment="production",
            auth_rate_limit_secret=SecretStr(
                "isolated-production-test-key-with-adequate-length"
            ),
            postgres_password=SecretStr("isolated-test-password"),
            postgres_sslmode="verify-full",
            postgres_sslrootcert="/isolated/test-ca.crt",
            cors_origins=["https://finsight.example.com"],
            smtp_username="test-user",
            smtp_password=SecretStr("isolated-smtp-password"),
            smtp_starttls=True,
            email_base_url="https://finsight.example.com",
        ),
    )
    response = api_client.get("/api/v1/dashboard/summary")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "authentication_required"
