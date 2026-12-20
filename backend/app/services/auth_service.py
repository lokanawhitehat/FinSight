import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import uuid4
from urllib.parse import urlencode

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.email import (
    EmailDeliveryError,
    ensure_email_transport,
    send_action_email,
)
from app.core.exceptions import APIException
from app.core.security import hash_password, verify_password
from app.models import AuthAttempt, AuthToken, User, UserSession
from app.repositories import user_repository

ATTEMPT_WINDOW = timedelta(minutes=15)
EMAIL_ATTEMPT_LIMIT = 5
IP_ATTEMPT_LIMIT = 30
GENERIC_EMAIL_RESPONSE = (
    "If the address can be used for this request, an email will be sent."
)
_DUMMY_PASSWORD_HASH = hash_password(secrets.token_urlsafe(32))


@dataclass(frozen=True)
class SessionCredentials:
    user: User
    session_token: str
    csrf_token: str


def _normalized_email(email: str) -> str:
    return email.strip().lower()


def _keyed_digest(label: str, value: str) -> str:
    secret = get_settings().auth_rate_limit_secret
    if secret is None or not secret.get_secret_value().strip():
        raise APIException(
            status_code=503,
            code="authentication_unavailable",
            message="Authentication is not configured.",
        )
    message = f"{label}:{value}".encode("utf-8")
    return hmac.new(
        secret.get_secret_value().encode("utf-8"),
        message,
        hashlib.sha256,
    ).hexdigest()


def _attempt_keys(email: str, client_ip: str) -> tuple[str, str]:
    return (
        _keyed_digest("email", _normalized_email(email)),
        _keyed_digest("ip", client_ip),
    )


def _is_rate_limited(
    db: Session,
    *,
    action: str,
    email_key: str,
    ip_key: str,
) -> bool:
    cutoff = datetime.now(UTC) - ATTEMPT_WINDOW
    db.execute(
        delete(AuthAttempt)
        .where(AuthAttempt.created_at < cutoff)
        .execution_options(synchronize_session=False)
    )
    email_attempts = db.scalar(
        select(func.count())
        .select_from(AuthAttempt)
        .where(
            AuthAttempt.action == action,
            AuthAttempt.email_key == email_key,
            AuthAttempt.created_at >= cutoff,
        )
    ) or 0
    ip_attempts = db.scalar(
        select(func.count())
        .select_from(AuthAttempt)
        .where(
            AuthAttempt.action == action,
            AuthAttempt.ip_key == ip_key,
            AuthAttempt.created_at >= cutoff,
        )
    ) or 0
    return (
        email_attempts >= EMAIL_ATTEMPT_LIMIT
        or ip_attempts >= IP_ATTEMPT_LIMIT
    )


def _record_attempt(
    db: Session,
    *,
    action: str,
    email_key: str,
    ip_key: str,
) -> None:
    db.add(
        AuthAttempt(
            attempt_id=uuid4().hex,
            action=action,
            email_key=email_key,
            ip_key=ip_key,
            created_at=datetime.now(UTC),
        )
    )


def _issue_token(
    db: Session,
    user: User,
    *,
    purpose: str,
    lifetime: timedelta,
) -> str:
    now = datetime.now(UTC)
    db.execute(
        delete(AuthToken).where(
            AuthToken.user_id == user.user_id,
            AuthToken.purpose == purpose,
        )
    )
    raw_token = secrets.token_urlsafe(32)
    db.add(
        AuthToken(
            token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
            user_id=user.user_id,
            purpose=purpose,
            expires_at=now + lifetime,
        )
    )
    return raw_token


def _send_token_email(user: User, raw_token: str, *, purpose: str) -> None:
    settings = get_settings()
    if purpose == "verify_email":
        route = "/verify-email"
        subject = "Verify your FinSight email address"
        lifetime = settings.email_verification_ttl_minutes
        action = "verify your email address"
    else:
        route = "/reset-password"
        subject = "Reset your FinSight password"
        lifetime = settings.password_reset_ttl_minutes
        action = "reset your password"
    link = (
        f"{settings.email_base_url.rstrip('/')}{route}?"
        f"{urlencode({'token': raw_token})}"
    )
    send_action_email(
        user.email or "",
        subject,
        (
            f"Use this link to {action}:\n\n{link}\n\n"
            f"This link expires in {lifetime} minutes and can only be used once. "
            "If you did not request this, you can ignore this message."
        ),
    )


def _rate_limit_action(
    db: Session,
    *,
    action: str,
    value: str,
    client_ip: str,
) -> tuple[str, str]:
    email_key, ip_key = _attempt_keys(value, client_ip)
    if _is_rate_limited(
        db,
        action=action,
        email_key=email_key,
        ip_key=ip_key,
    ):
        db.rollback()
        raise APIException(
            status_code=429,
            code="auth_rate_limited",
            message="Too many account requests. Try again later.",
        )
    _record_attempt(
        db,
        action=action,
        email_key=email_key,
        ip_key=ip_key,
    )
    return email_key, ip_key


def register_account(
    db: Session,
    *,
    email: str,
    password: str,
    display_name: str | None,
    client_ip: str,
) -> None:
    normalized_email = _normalized_email(email)
    email_key, ip_key = _attempt_keys(normalized_email, client_ip)
    if _is_rate_limited(
        db,
        action="register",
        email_key=email_key,
        ip_key=ip_key,
    ):
        db.rollback()
        raise APIException(
            status_code=429,
            code="auth_rate_limited",
            message="Too many account requests. Try again later.",
        )

    password_hash = hash_password(password)
    _record_attempt(
        db,
        action="register",
        email_key=email_key,
        ip_key=ip_key,
    )
    try:
        ensure_email_transport()
    except EmailDeliveryError:
        db.commit()
        raise
    if user_repository.get_user_by_email(db, normalized_email) is not None:
        db.commit()
        return

    user: User | None = None
    raw_token: str | None = None
    try:
        user = user_repository.create_account(
            db,
            user_id=f"user_{uuid4().hex}",
            email=normalized_email,
            password_hash=password_hash,
            display_name=display_name,
        )
        raw_token = _issue_token(
            db,
            user,
            purpose="verify_email",
            lifetime=timedelta(
                minutes=get_settings().email_verification_ttl_minutes
            ),
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        if user_repository.get_user_by_email(db, normalized_email) is None:
            raise
        _record_attempt(
            db,
            action="register",
            email_key=email_key,
            ip_key=ip_key,
        )
        db.commit()
        return
    if user is not None and raw_token is not None:
        _send_token_email(user, raw_token, purpose="verify_email")


def authenticate(
    db: Session,
    *,
    email: str,
    password: str,
    client_ip: str,
) -> SessionCredentials:
    normalized_email = _normalized_email(email)
    email_key, ip_key = _attempt_keys(normalized_email, client_ip)
    if _is_rate_limited(
        db,
        action="login",
        email_key=email_key,
        ip_key=ip_key,
    ):
        db.rollback()
        raise APIException(
            status_code=429,
            code="auth_rate_limited",
            message="Too many sign-in attempts. Try again later.",
        )

    user = user_repository.get_user_by_email(db, normalized_email)
    stored_hash = user.password_hash if user is not None else None
    password_valid = verify_password(
        password,
        stored_hash or _DUMMY_PASSWORD_HASH,
    )
    if (
        user is None
        or stored_hash is None
        or not password_valid
        or user.email_verified_at is None
    ):
        _record_attempt(
            db,
            action="login",
            email_key=email_key,
            ip_key=ip_key,
        )
        db.commit()
        raise APIException(
            status_code=401,
            code="invalid_credentials",
            message="Email or password is incorrect.",
        )

    db.execute(
        delete(AuthAttempt).where(
            AuthAttempt.action == "login",
            AuthAttempt.email_key == email_key,
        )
    )
    return _create_session(db, user)


def request_email_verification(
    db: Session,
    *,
    email: str,
    client_ip: str,
) -> None:
    normalized_email = _normalized_email(email)
    _rate_limit_action(
        db,
        action="resend_verify",
        value=normalized_email,
        client_ip=client_ip,
    )
    try:
        ensure_email_transport()
    except EmailDeliveryError:
        db.commit()
        raise
    user = user_repository.get_user_by_email(db, normalized_email)
    raw_token: str | None = None
    if user is not None and user.email_verified_at is None:
        raw_token = _issue_token(
            db,
            user,
            purpose="verify_email",
            lifetime=timedelta(
                minutes=get_settings().email_verification_ttl_minutes
            ),
        )
    db.commit()
    if raw_token is not None and user is not None:
        _send_token_email(user, raw_token, purpose="verify_email")


def verify_email(db: Session, *, raw_token: str, client_ip: str) -> None:
    _rate_limit_action(
        db,
        action="verify_email",
        value=raw_token,
        client_ip=client_ip,
    )
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    token = db.scalar(
        select(AuthToken)
        .where(
            AuthToken.token_hash == token_hash,
            AuthToken.purpose == "verify_email",
            AuthToken.used_at.is_(None),
            AuthToken.expires_at > datetime.now(UTC),
        )
        .with_for_update()
    )
    if token is None:
        db.commit()
        raise APIException(
            status_code=400,
            code="account_link_invalid",
            message="This link is invalid or has expired.",
        )
    user = db.get(User, token.user_id)
    if user is None:
        db.rollback()
        raise APIException(
            status_code=400,
            code="account_link_invalid",
            message="This link is invalid or has expired.",
        )
    now = datetime.now(UTC)
    token.used_at = now
    if user.email_verified_at is None:
        user.email_verified_at = now
    db.commit()


def request_password_reset(
    db: Session,
    *,
    email: str,
    client_ip: str,
) -> None:
    normalized_email = _normalized_email(email)
    _rate_limit_action(
        db,
        action="pw_reset_req",
        value=normalized_email,
        client_ip=client_ip,
    )
    try:
        ensure_email_transport()
    except EmailDeliveryError:
        db.commit()
        raise
    user = user_repository.get_user_by_email(db, normalized_email)
    raw_token: str | None = None
    if user is not None and user.email_verified_at is not None:
        raw_token = _issue_token(
            db,
            user,
            purpose="password_reset",
            lifetime=timedelta(minutes=get_settings().password_reset_ttl_minutes),
        )
    db.commit()
    if raw_token is not None and user is not None:
        _send_token_email(user, raw_token, purpose="password_reset")


def reset_password(
    db: Session,
    *,
    raw_token: str,
    new_password: str,
    client_ip: str,
) -> None:
    _rate_limit_action(
        db,
        action="pw_reset",
        value=raw_token,
        client_ip=client_ip,
    )
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    token = db.scalar(
        select(AuthToken)
        .where(
            AuthToken.token_hash == token_hash,
            AuthToken.purpose == "password_reset",
            AuthToken.used_at.is_(None),
            AuthToken.expires_at > datetime.now(UTC),
        )
        .with_for_update()
    )
    if token is None:
        db.commit()
        raise APIException(
            status_code=400,
            code="account_link_invalid",
            message="This link is invalid or has expired.",
        )
    user = db.get(User, token.user_id)
    if user is None:
        db.rollback()
        raise APIException(
            status_code=400,
            code="account_link_invalid",
            message="This link is invalid or has expired.",
        )
    now = datetime.now(UTC)
    token.used_at = now
    user.password_hash = hash_password(new_password)
    for session in db.scalars(
        select(UserSession)
        .where(
            UserSession.user_id == user.user_id,
            UserSession.revoked_at.is_(None),
        )
        .with_for_update()
    ):
        session.revoked_at = now
    db.commit()


def _create_session(db: Session, user: User) -> SessionCredentials:
    settings = get_settings()
    now = datetime.now(UTC)
    db.execute(
        delete(UserSession).where(
            (UserSession.expires_at <= now)
            | (UserSession.revoked_at < now - timedelta(days=30))
        ).execution_options(synchronize_session=False)
    )
    session_token = secrets.token_urlsafe(32)
    csrf_token = secrets.token_urlsafe(32)
    db.add(
        UserSession(
            token_hash=hashlib.sha256(session_token.encode("utf-8")).hexdigest(),
            user_id=user.user_id,
            csrf_token=csrf_token,
            expires_at=now + timedelta(seconds=settings.session_lifetime_seconds),
        )
    )
    db.commit()
    return SessionCredentials(user, session_token, csrf_token)


def get_session(db: Session, session_token: str | None) -> UserSession | None:
    if not session_token:
        return None
    token_hash = hashlib.sha256(session_token.encode("utf-8")).hexdigest()
    return db.scalar(
        select(UserSession)
        .options(joinedload(UserSession.user))
        .where(
            UserSession.token_hash == token_hash,
            UserSession.revoked_at.is_(None),
            UserSession.expires_at > datetime.now(UTC),
        )
    )


def revoke_session(
    db: Session,
    session_token: str | None,
    csrf_token: str | None,
) -> bool:
    session = get_session(db, session_token)
    if session is None:
        return False
    if not csrf_token or not hmac.compare_digest(session.csrf_token, csrf_token):
        raise APIException(
            status_code=403,
            code="csrf_validation_failed",
            message="The request could not be verified.",
        )
    session.revoked_at = datetime.now(UTC)
    db.commit()
    return True


def update_profile(
    db: Session,
    user: User,
    values: dict[str, object],
) -> User:
    normalized_values = dict(values)
    raw_token: str | None = None
    if "email" in normalized_values:
        email = str(normalized_values["email"]).strip().lower()
        existing = user_repository.get_user_by_email(db, email)
        if existing is not None and existing.user_id != user.user_id:
            raise APIException(
                status_code=409,
                code="profile_conflict",
                message="The profile could not be updated.",
            )
        normalized_values["email"] = email
        if email != (user.email or "").strip().lower():
            try:
                ensure_email_transport()
            except EmailDeliveryError:
                db.rollback()
                raise
            user.email_verified_at = None
            raw_token = _issue_token(
                db,
                user,
                purpose="verify_email",
                lifetime=timedelta(
                    minutes=get_settings().email_verification_ttl_minutes
                ),
            )

    for field, value in normalized_values.items():
        setattr(user, field, value)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise APIException(
            status_code=409,
            code="profile_conflict",
            message="The profile could not be updated.",
        ) from error
    if raw_token is not None:
        _send_token_email(user, raw_token, purpose="verify_email")
    return user


def change_password(
    db: Session,
    user: User,
    *,
    current_password: str,
    new_password: str,
) -> SessionCredentials:
    stored_hash = user.password_hash
    if stored_hash is None or not verify_password(current_password, stored_hash):
        raise APIException(
            status_code=400,
            code="current_password_invalid",
            message="The current password is incorrect.",
        )

    user.password_hash = hash_password(new_password)
    now = datetime.now(UTC)
    sessions = db.scalars(
        select(UserSession).where(
            UserSession.user_id == user.user_id,
            UserSession.revoked_at.is_(None),
        ).with_for_update()
    )
    for session in sessions:
        session.revoked_at = now
    return _create_session(db, user)
