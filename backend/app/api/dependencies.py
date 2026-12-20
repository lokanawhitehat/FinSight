from collections.abc import Generator
import hmac

from fastapi import Depends, Header, Request
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import APIException
from app.database.connection import get_session
from app.models import User
from app.services import auth_service


def get_db() -> Generator[Session, None, None]:
    yield from get_session()


def get_current_user(
    request: Request,
    csrf_token: str | None = Header(
        default=None,
        alias="X-CSRF-Token",
        description="Required for state-changing requests made with a session cookie.",
    ),
    db: Session = Depends(get_db),
) -> User:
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
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        submitted_token = csrf_token or ""
        if not submitted_token or not hmac.compare_digest(
            session.csrf_token,
            submitted_token,
        ):
            raise APIException(
                status_code=403,
                code="csrf_validation_failed",
                message="The request could not be verified.",
            )
    return session.user


def get_current_user_id(user: User = Depends(get_current_user)) -> str:
    return user.user_id


DatabaseSession = Depends(get_db)
AuthenticatedUser = Depends(get_current_user)
AuthenticatedUserId = Depends(get_current_user_id)
