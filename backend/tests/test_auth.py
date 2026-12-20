from datetime import UTC, datetime, timedelta
from hashlib import sha256
from urllib.parse import parse_qs, urlsplit

from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError
import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import app.api.auth as auth_api
import app.api.dependencies as dependencies
import app.main as app_main
import app.services.auth_service as auth_service
from app.core.config import Settings
from app.core.security import hash_password, verify_password
from app.models import AuthAttempt, AuthToken, Transaction, User, UserSession


ORIGIN = "http://localhost:3000"
DEMO_EMAIL = "demo@example.com"
DEMO_PASSWORD = "Correct Horse Battery Staple 7!"


def _login(
    client: TestClient,
    email: str = DEMO_EMAIL,
    password: str = DEMO_PASSWORD,
) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/login",
        headers={"Origin": ORIGIN},
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    result = response.json()
    client.headers.update({"X-CSRF-Token": result["csrf_token"]})
    return result


def test_registration_response_does_not_disclose_existing_emails(
    api_client: TestClient,
    database_session: Session,
    outgoing_emails: list[tuple[str, str, str]],
) -> None:
    payload = {
        "email": "New.User@example.com",
        "password": "A much longer passphrase 2026",
        "display_name": "New User",
    }
    new_account = api_client.post(
        "/api/v1/auth/register",
        headers={"Origin": ORIGIN},
        json=payload,
    )
    existing_account = api_client.post(
        "/api/v1/auth/register",
        headers={"Origin": ORIGIN},
        json={**payload, "email": "new.user@EXAMPLE.com"},
    )

    assert new_account.status_code == existing_account.status_code == 202
    assert new_account.json() == existing_account.json()
    assert len(outgoing_emails) == 1
    assert outgoing_emails[0][0] == "new.user@example.com"
    verification_link = next(
        line for line in outgoing_emails[0][2].splitlines() if "token=" in line
    )
    verification_token = parse_qs(urlsplit(verification_link).query)["token"][0]
    verified = api_client.post(
        "/api/v1/auth/verify-email",
        headers={"Origin": ORIGIN},
        json={"token": verification_token},
    )
    assert verified.status_code == 200
    reused_token = api_client.post(
        "/api/v1/auth/verify-email",
        headers={"Origin": ORIGIN},
        json={"token": verification_token},
    )
    assert reused_token.status_code == 400
    _login(
        api_client,
        "new.user@example.com",
        "A much longer passphrase 2026",
    )
    summary = api_client.get("/api/v1/dashboard/summary")
    assert summary.status_code == 200
    assert summary.json()["transaction_count"] == 0
    assert summary.json()["total_income_cents"] == 0
    assert database_session.scalar(
        select(func.count()).select_from(Transaction)
    ) == 3


def test_login_failures_are_generic_and_session_cookie_is_protected(
    api_client: TestClient,
    database_session: Session,
) -> None:
    wrong_password = api_client.post(
        "/api/v1/auth/login",
        headers={"Origin": ORIGIN},
        json={"email": DEMO_EMAIL, "password": "incorrect passphrase"},
    )
    unknown_email = api_client.post(
        "/api/v1/auth/login",
        headers={"Origin": ORIGIN},
        json={"email": "missing@example.com", "password": "incorrect passphrase"},
    )
    legacy_user = database_session.get(User, "other")
    assert legacy_user is not None
    legacy_user.email = "legacy@example.com"
    database_session.commit()
    legacy_account = api_client.post(
        "/api/v1/auth/login",
        headers={"Origin": ORIGIN},
        json={"email": "legacy@example.com", "password": DEMO_PASSWORD},
    )
    assert (
        wrong_password.status_code
        == unknown_email.status_code
        == legacy_account.status_code
        == 401
    )
    assert wrong_password.json()["error"]["code"] == unknown_email.json()["error"]["code"]
    assert (
        wrong_password.json()["error"]["message"]
        == unknown_email.json()["error"]["message"]
    )
    assert (
        wrong_password.json()["error"]["message"]
        == legacy_account.json()["error"]["message"]
    )

    login = api_client.post(
        "/api/v1/auth/login",
        headers={"Origin": ORIGIN},
        json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD},
    )
    assert login.status_code == 200
    cookie = login.headers["set-cookie"]
    assert "HttpOnly" in cookie
    assert "SameSite=lax" in cookie
    assert "Secure" not in cookie
    raw_token = api_client.cookies.get("finsight_session")
    assert raw_token
    stored_session = database_session.get(
        UserSession,
        sha256(raw_token.encode("utf-8")).hexdigest(),
    )
    assert stored_session is not None
    assert stored_session.token_hash != raw_token
    assert login.json()["csrf_token"] == stored_session.csrf_token


def test_unverified_accounts_cannot_create_a_session(
    api_client: TestClient,
    database_session: Session,
    outgoing_emails: list[tuple[str, str, str]],
) -> None:
    response = api_client.post(
        "/api/v1/auth/register",
        headers={"Origin": ORIGIN},
        json={
            "email": "pending@example.com",
            "password": "A sufficiently long passphrase",
        },
    )
    assert response.status_code == 202
    attempt = api_client.post(
        "/api/v1/auth/login",
        headers={"Origin": ORIGIN},
        json={
            "email": "pending@example.com",
            "password": "A sufficiently long passphrase",
        },
    )
    assert attempt.status_code == 401
    assert attempt.json()["error"]["code"] == "invalid_credentials"
    account = database_session.query(User).filter_by(email="pending@example.com").one()
    assert account.email_verified_at is None


def test_password_reset_is_generic_single_use_and_revokes_sessions(
    api_client: TestClient,
    database_session: Session,
    outgoing_emails: list[tuple[str, str, str]],
) -> None:
    known = api_client.post(
        "/api/v1/auth/password-reset/request",
        headers={"Origin": ORIGIN},
        json={"email": DEMO_EMAIL},
    )
    unknown = api_client.post(
        "/api/v1/auth/password-reset/request",
        headers={"Origin": ORIGIN},
        json={"email": "missing@example.com"},
    )
    assert known.status_code == unknown.status_code == 202
    assert known.json() == unknown.json()
    assert len(outgoing_emails) == 1
    reset_link = next(
        line for line in outgoing_emails[0][2].splitlines() if "token=" in line
    )
    reset_token = parse_qs(urlsplit(reset_link).query)["token"][0]
    _login(api_client)
    old_session_hash = sha256(
        api_client.cookies.get("finsight_session").encode("utf-8")
    ).hexdigest()
    new_password = "A new secure password passphrase"
    response = api_client.post(
        "/api/v1/auth/password-reset/confirm",
        headers={"Origin": ORIGIN},
        json={"token": reset_token, "new_password": new_password},
    )
    assert response.status_code == 200
    assert database_session.get(UserSession, old_session_hash).revoked_at is not None
    assert api_client.get("/api/v1/auth/me").status_code == 401
    repeated = api_client.post(
        "/api/v1/auth/password-reset/confirm",
        headers={"Origin": ORIGIN},
        json={"token": reset_token, "new_password": new_password},
    )
    assert repeated.status_code == 400
    old_login = api_client.post(
        "/api/v1/auth/login",
        headers={"Origin": ORIGIN},
        json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD},
    )
    assert old_login.status_code == 401
    new_login = api_client.post(
        "/api/v1/auth/login",
        headers={"Origin": ORIGIN},
        json={"email": DEMO_EMAIL, "password": new_password},
    )
    assert new_login.status_code == 200


def test_password_reset_token_expiration_is_enforced(
    api_client: TestClient,
    database_session: Session,
    outgoing_emails: list[tuple[str, str, str]],
) -> None:
    requested = api_client.post(
        "/api/v1/auth/password-reset/request",
        headers={"Origin": ORIGIN},
        json={"email": DEMO_EMAIL},
    )
    assert requested.status_code == 202
    reset_link = next(
        line for line in outgoing_emails[0][2].splitlines() if "token=" in line
    )
    reset_token = parse_qs(urlsplit(reset_link).query)["token"][0]
    token = database_session.get(
        AuthToken,
        sha256(reset_token.encode("utf-8")).hexdigest(),
    )
    assert token is not None
    token.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    database_session.commit()

    response = api_client.post(
        "/api/v1/auth/password-reset/confirm",
        headers={"Origin": ORIGIN},
        json={
            "token": reset_token,
            "new_password": "A new secure password passphrase",
        },
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "account_link_invalid"


def test_malformed_stored_password_hash_is_a_generic_login_failure(
    api_client: TestClient,
    database_session: Session,
) -> None:
    user = database_session.get(User, "demo")
    assert user is not None
    user.password_hash = "malformed-password-hash"
    database_session.commit()

    response = api_client.post(
        "/api/v1/auth/login",
        headers={"Origin": ORIGIN},
        json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD},
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"
    assert "malformed-password-hash" not in response.text


def test_password_hashes_use_argon2id_and_verify_passphrases() -> None:
    password = "A sufficiently long test passphrase."
    encoded = hash_password(password)

    assert encoded.startswith("$argon2id$")
    assert verify_password(password, encoded)
    assert not verify_password("a different passphrase", encoded)


def test_financial_api_requires_authentication_across_resource_groups(
    api_client: TestClient,
) -> None:
    api_client.cookies.clear()
    api_client.headers.pop("X-CSRF-Token", None)
    protected_paths = (
        "/api/v1/dashboard/summary",
        "/api/v1/dashboard/trends",
        "/api/v1/dashboard/categories",
        "/api/v1/dashboard/cash-flow",
        "/api/v1/dashboard/savings",
        "/api/v1/income/breakdown",
        "/api/v1/expenses/breakdown",
        "/api/v1/transactions",
        "/api/v1/transactions/other-income",
        "/api/v1/budgets",
        "/api/v1/budgets/overview",
        "/api/v1/reports/summary",
    )
    for path in protected_paths:
        response = api_client.get(path)
        assert response.status_code == 401, path
        assert response.json()["error"]["code"] == "authentication_required"
    protected_writes = (
        ("POST", "/api/v1/transactions", {"transaction_date": "2025-01-01"}),
        ("PATCH", "/api/v1/transactions/demo-expense", {"amount_cents": 10_000}),
        ("DELETE", "/api/v1/transactions/demo-expense", None),
        ("POST", "/api/v1/budgets", {"category": "Groceries"}),
    )
    for method, path, body in protected_writes:
        response = api_client.request(method, path, json=body)
        assert response.status_code == 401, f"{method} {path}"


def test_production_session_cookie_uses_host_prefix_and_secure_flag(
    api_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = Settings(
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
    )
    monkeypatch.setattr(auth_api, "get_settings", lambda: settings)
    monkeypatch.setattr(dependencies, "get_settings", lambda: settings)
    monkeypatch.setattr(auth_service, "get_settings", lambda: settings)
    monkeypatch.setattr(app_main, "settings", settings)

    response = api_client.post(
        "/api/v1/auth/login",
        headers={"Origin": "https://finsight.example.com"},
        json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD},
    )

    assert response.status_code == 200
    cookie = response.headers["set-cookie"]
    assert cookie.startswith("__Host-finsight_session=")
    assert "Secure" in cookie
    assert "HttpOnly" in cookie
    assert response.headers["Strict-Transport-Security"].startswith("max-age=")
    assert settings.database_url().query == {
        "sslmode": "verify-full",
        "sslrootcert": "/isolated/test-ca.crt",
    }


def test_state_changes_require_valid_origin_and_csrf(
    api_client: TestClient,
) -> None:
    api_client.headers.pop("X-CSRF-Token", None)
    missing_token = api_client.patch(
        "/api/v1/transactions/demo-expense",
        headers={"Origin": ORIGIN},
        json={"amount_cents": 10_000},
    )
    assert missing_token.status_code == 403
    assert missing_token.json()["error"]["code"] == "csrf_validation_failed"

    csrf_token = _login(api_client)["csrf_token"]
    disallowed_origin = api_client.patch(
        "/api/v1/transactions/demo-expense",
        headers={
            "Origin": "https://attacker.example",
            "X-CSRF-Token": csrf_token,
        },
        json={"amount_cents": 10_000},
    )
    assert disallowed_origin.status_code == 403
    assert disallowed_origin.json()["error"]["code"] == "origin_not_allowed"


def test_logout_revokes_the_server_session(
    api_client: TestClient,
    database_session: Session,
) -> None:
    current = _login(api_client)
    raw_token = api_client.cookies.get("finsight_session")
    assert raw_token
    token_hash = sha256(raw_token.encode("utf-8")).hexdigest()

    logout = api_client.post(
        "/api/v1/auth/logout",
        headers={"Origin": ORIGIN, "X-CSRF-Token": current["csrf_token"]},
    )
    assert logout.status_code == 204
    assert database_session.get(UserSession, token_hash).revoked_at is not None
    assert api_client.get("/api/v1/auth/me").status_code == 401


def test_password_change_rotates_session_and_invalidates_old_password(
    api_client: TestClient,
    database_session: Session,
) -> None:
    session = _login(api_client)
    old_token = api_client.cookies.get("finsight_session")
    assert old_token
    old_hash = sha256(old_token.encode("utf-8")).hexdigest()
    new_password = "A different and longer passphrase 2026"

    response = api_client.post(
        "/api/v1/auth/change-password",
        headers={"Origin": ORIGIN, "X-CSRF-Token": session["csrf_token"]},
        json={
            "current_password": DEMO_PASSWORD,
            "new_password": new_password,
        },
    )
    assert response.status_code == 200
    assert api_client.cookies.get("finsight_session") != old_token
    assert database_session.get(UserSession, old_hash).revoked_at is not None
    assert api_client.get("/api/v1/auth/me").status_code == 200

    old_password = api_client.post(
        "/api/v1/auth/login",
        headers={"Origin": ORIGIN},
        json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD},
    )
    assert old_password.status_code == 401
    new_login = api_client.post(
        "/api/v1/auth/login",
        headers={"Origin": ORIGIN},
        json={"email": DEMO_EMAIL, "password": new_password},
    )
    assert new_login.status_code == 200


def test_profile_updates_normalize_email_and_require_unique_address(
    api_client: TestClient,
    database_session: Session,
    outgoing_emails: list[tuple[str, str, str]],
) -> None:
    response = api_client.patch(
        "/api/v1/auth/me",
        headers={"Origin": ORIGIN},
        json={"email": "Demo.User@Example.com", "display_name": "  Demo User  "},
    )
    assert response.status_code == 200
    assert response.json()["user"]["email"] == "demo.user@example.com"
    assert response.json()["user"]["display_name"] == "Demo User"
    assert response.json()["user"]["email_verified"] is False
    assert outgoing_emails[-1][0] == "demo.user@example.com"

    other_user = database_session.get(User, "other")
    assert other_user is not None
    other_user.email = "other@example.com"
    database_session.commit()
    duplicate = api_client.patch(
        "/api/v1/auth/me",
        headers={"Origin": ORIGIN},
        json={"email": "other@example.com"},
    )
    assert duplicate.status_code == 409
    assert "other@example.com" not in duplicate.text


def test_email_uniqueness_is_case_insensitive_in_the_database(
    database_session: Session,
) -> None:
    database_session.add_all(
        [
            User(
                user_id="normalized",
                email="demo@example.com",
                password_hash="not-used",
            ),
            User(
                user_id="case-variant",
                email="DEMO@EXAMPLE.COM",
                password_hash="not-used",
            ),
        ]
    )
    with pytest.raises(IntegrityError):
        database_session.commit()
    database_session.rollback()


def test_login_rate_limit_is_applied_without_disclosing_credentials(
    api_client: TestClient,
    database_session: Session,
) -> None:
    for _ in range(5):
        response = api_client.post(
            "/api/v1/auth/login",
            headers={"Origin": ORIGIN},
            json={"email": DEMO_EMAIL, "password": "wrong passphrase"},
        )
        assert response.status_code == 401

    blocked = api_client.post(
        "/api/v1/auth/login",
        headers={"Origin": ORIGIN},
        json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD},
    )
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "auth_rate_limited"
    assert DEMO_PASSWORD not in blocked.text
    assert database_session.scalar(
        select(func.count()).select_from(AuthAttempt)
    ) == 5


def test_expired_session_is_rejected(
    api_client: TestClient,
    database_session: Session,
) -> None:
    _login(api_client)
    raw_token = api_client.cookies.get("finsight_session")
    assert raw_token
    stored_session = database_session.get(
        UserSession,
        sha256(raw_token.encode("utf-8")).hexdigest(),
    )
    assert stored_session is not None
    stored_session.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    database_session.commit()

    assert api_client.get("/api/v1/auth/me").status_code == 401


def test_production_settings_require_secrets_and_https_origins() -> None:
    with pytest.raises(ValidationError, match="AUTH_RATE_LIMIT_SECRET"):
        Settings(
            _env_file=None,
            app_environment="production",
            cors_origins=["https://finsight.example.com"],
            smtp_username="test-user",
            smtp_password=SecretStr("isolated-smtp-password"),
            smtp_starttls=True,
            email_base_url="https://finsight.example.com",
        )
    with pytest.raises(ValidationError, match="HTTPS origins"):
        Settings(
            _env_file=None,
            app_environment="production",
            auth_rate_limit_secret=SecretStr(
                "test-production-key-with-adequate-length"
            ),
            postgres_password=SecretStr("test-database-password"),
            postgres_sslmode="verify-full",
            postgres_sslrootcert="/isolated/test-ca.crt",
            cors_origins=["http://localhost:3000"],
            smtp_username="test-user",
            smtp_password=SecretStr("isolated-smtp-password"),
            smtp_starttls=True,
            email_base_url="https://finsight.example.com",
        )

    settings = Settings(
        _env_file=None,
        app_environment="production",
        auth_rate_limit_secret=SecretStr(
            "test-production-key-with-adequate-length"
        ),
        postgres_password=SecretStr("test-database-password"),
        postgres_sslmode="verify-full",
        postgres_sslrootcert="/isolated/test-ca.crt",
        cors_origins=["https://finsight.example"],
        smtp_username="test-user",
        smtp_password=SecretStr("isolated-smtp-password"),
        smtp_starttls=True,
        email_base_url="https://finsight.example",
    )
    assert settings.session_cookie_name == "__Host-finsight_session"
    assert settings.session_cookie_secure is True
    with pytest.raises(ValidationError, match="verify-full"):
        Settings(
            _env_file=None,
            app_environment="production",
            auth_rate_limit_secret=SecretStr(
                "test-production-key-with-adequate-length"
            ),
            postgres_password=SecretStr("test-database-password"),
            postgres_sslmode="prefer",
            postgres_sslrootcert="/isolated/test-ca.crt",
            cors_origins=["https://finsight.example"],
            smtp_username="test-user",
            smtp_password=SecretStr("isolated-smtp-password"),
            smtp_starttls=True,
            email_base_url="https://finsight.example",
        )


def test_openapi_documents_auth_schemas_examples_and_csrf_header(
    api_client: TestClient,
) -> None:
    schema = api_client.get("/openapi.json").json()
    register = schema["paths"]["/api/v1/auth/register"]["post"]
    login = schema["paths"]["/api/v1/auth/login"]["post"]
    logout = schema["paths"]["/api/v1/auth/logout"]["post"]

    assert register["requestBody"]["content"]["application/json"]["schema"]
    assert login["responses"]["200"]["content"]["application/json"]["schema"]
    assert logout["responses"]["204"]
    assert any(
        parameter["name"] == "X-CSRF-Token"
        for parameter in logout.get("parameters", [])
    )
    assert schema["components"]["schemas"]["UserRegistration"]["examples"]
    assert schema["components"]["schemas"]["AuthSessionResponse"]["examples"]
