from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User


def get_user(db: Session, user_id: str) -> User | None:
    if not isinstance(user_id, str) or not user_id.strip():
        raise ValueError("user_id must be a non-empty string")
    return db.get(User, user_id.strip())


def get_user_by_email(db: Session, email: str) -> User | None:
    normalized_email = email.strip().casefold()
    if not normalized_email:
        raise ValueError("email must be non-empty")
    return db.scalar(select(User).where(User.email == normalized_email))


def create_user(db: Session, user_id: str) -> User:
    if not isinstance(user_id, str):
        raise ValueError("user_id must be a non-empty string")
    normalized_user_id = user_id.strip()
    if not normalized_user_id:
        raise ValueError("user_id must be a non-empty string")
    existing = db.get(User, normalized_user_id)
    if existing is not None:
        return existing
    user = User(user_id=normalized_user_id)
    db.add(user)
    db.flush()
    return user


def create_account(
    db: Session,
    *,
    user_id: str,
    email: str,
    password_hash: str,
    display_name: str | None,
) -> User:
    user = User(
        user_id=user_id,
        email=email.strip().casefold(),
        password_hash=password_hash,
        display_name=display_name,
    )
    db.add(user)
    db.flush()
    return user


def list_users(db: Session) -> list[User]:
    return list(db.scalars(select(User).order_by(User.user_id)))
