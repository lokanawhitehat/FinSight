from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connection import Base


class AuthAttempt(Base):
    __tablename__ = "auth_attempts"
    __table_args__ = (
        CheckConstraint(
            "action IN ('login', 'register', 'verify_email', "
            "'resend_verify', 'pw_reset_req', 'pw_reset')",
            name="ck_auth_attempts_action",
        ),
        Index("ix_auth_attempts_email_time", "action", "email_key", "created_at"),
        Index("ix_auth_attempts_ip_time", "action", "ip_key", "created_at"),
    )

    attempt_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    action: Mapped[str] = mapped_column(String(16), nullable=False)
    email_key: Mapped[str] = mapped_column(String(64), nullable=False)
    ip_key: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
