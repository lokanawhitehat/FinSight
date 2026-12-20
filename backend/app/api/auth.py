from fastapi import APIRouter, Header, Request, Response
from sqlalchemy.orm import Session

from app.api.dependencies import AuthenticatedUser, DatabaseSession
from app.api.error_responses import ERROR_RESPONSES
from app.core.config import get_settings
from app.core.exceptions import APIException
from app.models import User
from app.schemas.user import (
    AuthSessionResponse,
    EmailActionResponse,
    EmailAddressRequest,
    EmailTokenRequest,
    PasswordChange,
    PasswordResetConfirmation,
    RegistrationResponse,
    UserLogin,
    UserProfileUpdate,
    UserRegistration,
    UserResponse,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["authentication"], responses=ERROR_RESPONSES)
REGISTRATION_MESSAGE = (
    "If the address can be registered, a verification email will be sent."
)
GENERIC_EMAIL_MESSAGE = (
    "If the address can be used for this request, an email will be sent."
)


def _client_ip(request: Request) -> str:
    if request.client is None:
        return "unknown"
    return request.client.host


def _session_response(user: User, csrf_token: str) -> AuthSessionResponse:
    return AuthSessionResponse(
        user=UserResponse.model_validate(user),
        csrf_token=csrf_token,
    )


def _set_session_cookie(response: Response, session_token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.session_cookie_name,
        value=session_token,
        max_age=settings.session_lifetime_seconds,
        path="/",
        secure=settings.session_cookie_secure,
        httponly=True,
        samesite="lax",
    )


def _clear_session_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        secure=settings.session_cookie_secure,
        httponly=True,
        samesite="lax",
    )


@router.post(
    "/register",
    response_model=RegistrationResponse,
    status_code=202,
    summary="Register an account",
    description=(
        "Create an account with an email address and password. The generic "
        "response avoids confirming whether an email address already exists."
    ),
)
def register(
    values: UserRegistration,
    request: Request,
    db: Session = DatabaseSession,
) -> RegistrationResponse:
    auth_service.register_account(
        db,
        email=str(values.email),
        password=values.password,
        display_name=values.display_name,
        client_ip=_client_ip(request),
    )
    return RegistrationResponse(message=REGISTRATION_MESSAGE)


@router.post(
    "/verify-email",
    response_model=EmailActionResponse,
    summary="Verify an email address",
)
def verify_email(
    values: EmailTokenRequest,
    request: Request,
    db: Session = DatabaseSession,
) -> EmailActionResponse:
    auth_service.verify_email(
        db,
        raw_token=values.token,
        client_ip=_client_ip(request),
    )
    return EmailActionResponse(message="Email address verified. You can sign in.")


@router.post(
    "/resend-verification",
    response_model=EmailActionResponse,
    status_code=202,
    summary="Request an email verification link",
)
def resend_verification(
    values: EmailAddressRequest,
    request: Request,
    db: Session = DatabaseSession,
) -> EmailActionResponse:
    auth_service.request_email_verification(
        db,
        email=str(values.email),
        client_ip=_client_ip(request),
    )
    return EmailActionResponse(message=GENERIC_EMAIL_MESSAGE)


@router.post(
    "/password-reset/request",
    response_model=EmailActionResponse,
    status_code=202,
    summary="Request a password reset link",
)
def request_password_reset(
    values: EmailAddressRequest,
    request: Request,
    db: Session = DatabaseSession,
) -> EmailActionResponse:
    auth_service.request_password_reset(
        db,
        email=str(values.email),
        client_ip=_client_ip(request),
    )
    return EmailActionResponse(message=GENERIC_EMAIL_MESSAGE)


@router.post(
    "/password-reset/confirm",
    response_model=EmailActionResponse,
    summary="Set a new password with a reset link",
)
def confirm_password_reset(
    values: PasswordResetConfirmation,
    request: Request,
    db: Session = DatabaseSession,
) -> EmailActionResponse:
    auth_service.reset_password(
        db,
        raw_token=values.token,
        new_password=values.new_password,
        client_ip=_client_ip(request),
    )
    return EmailActionResponse(
        message="Password updated. Sign in with your new password."
    )


@router.post(
    "/login",
    response_model=AuthSessionResponse,
    summary="Log in",
    description="Create an opaque server-side session and set an HTTP-only cookie.",
)
def login(
    values: UserLogin,
    request: Request,
    response: Response,
    db: Session = DatabaseSession,
) -> AuthSessionResponse:
    credentials = auth_service.authenticate(
        db,
        email=str(values.email),
        password=values.password,
        client_ip=_client_ip(request),
    )
    _set_session_cookie(response, credentials.session_token)
    return _session_response(credentials.user, credentials.csrf_token)


@router.post(
    "/logout",
    status_code=204,
    summary="Log out",
    description="Revoke the current server-side session and clear its cookie.",
)
def logout(
    request: Request,
    response: Response,
    csrf_token: str | None = Header(
        default=None,
        alias="X-CSRF-Token",
        description="Session-bound CSRF token required when a session is active.",
    ),
    db: Session = DatabaseSession,
) -> Response:
    settings = get_settings()
    token = request.cookies.get(settings.session_cookie_name)
    auth_service.revoke_session(db, token, csrf_token)
    _clear_session_cookie(response)
    response.status_code = 204
    return response


@router.get(
    "/me",
    response_model=AuthSessionResponse,
    summary="Get the current profile",
)
def current_profile(
    request: Request,
    user: User = AuthenticatedUser,
    db: Session = DatabaseSession,
) -> AuthSessionResponse:
    settings = get_settings()
    session = auth_service.get_session(
        db,
        request.cookies.get(settings.session_cookie_name),
    )
    if session is None:
        raise APIException(
            status_code=401,
            code="authentication_required",
            message="Authentication is required.",
        )
    return _session_response(user, session.csrf_token)


@router.patch(
    "/me",
    response_model=AuthSessionResponse,
    summary="Update the current profile",
)
def update_current_profile(
    values: UserProfileUpdate,
    request: Request,
    user: User = AuthenticatedUser,
    db: Session = DatabaseSession,
) -> AuthSessionResponse:
    updated_user = auth_service.update_profile(
        db,
        user,
        values.model_dump(exclude_unset=True, mode="python"),
    )
    settings = get_settings()
    session = auth_service.get_session(
        db,
        request.cookies.get(settings.session_cookie_name),
    )
    if session is None:
        raise APIException(
            status_code=401,
            code="authentication_required",
            message="Authentication is required.",
        )
    return _session_response(updated_user, session.csrf_token)


@router.post(
    "/change-password",
    response_model=AuthSessionResponse,
    summary="Change the current password",
    description="Revoke prior sessions and issue a new session after password change.",
)
def change_password(
    values: PasswordChange,
    response: Response,
    user: User = AuthenticatedUser,
    db: Session = DatabaseSession,
) -> AuthSessionResponse:
    credentials = auth_service.change_password(
        db,
        user,
        current_password=values.current_password,
        new_password=values.new_password,
    )
    _set_session_cookie(response, credentials.session_token)
    return _session_response(credentials.user, credentials.csrf_token)
