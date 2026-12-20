"""Add user credentials, server-side sessions, and auth throttling.

Revision ID: 0002_authentication
Revises: 0001_initial
"""

from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0002_authentication"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("email", sa.String(length=320), nullable=True))
    op.add_column(
        "users",
        sa.Column("password_hash", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "users",
        sa.Column("display_name", sa.String(length=80), nullable=True),
    )
    op.create_index(
        "uq_users_email_normalized",
        "users",
        [sa.text("lower(email)")],
        unique=True,
    )

    op.create_table(
        "user_sessions",
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("csrf_token", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.user_id"],
            name="fk_user_sessions_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("token_hash", name="pk_user_sessions"),
    )
    op.create_index(
        "ix_user_sessions_user_expiry",
        "user_sessions",
        ["user_id", "expires_at"],
    )

    op.create_table(
        "auth_attempts",
        sa.Column("attempt_id", sa.String(length=32), nullable=False),
        sa.Column("action", sa.String(length=16), nullable=False),
        sa.Column("email_key", sa.String(length=64), nullable=False),
        sa.Column("ip_key", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "action IN ('login', 'register')",
            name="ck_auth_attempts_action",
        ),
        sa.PrimaryKeyConstraint("attempt_id", name="pk_auth_attempts"),
    )
    op.create_index(
        "ix_auth_attempts_email_time",
        "auth_attempts",
        ["action", "email_key", "created_at"],
    )
    op.create_index(
        "ix_auth_attempts_ip_time",
        "auth_attempts",
        ["action", "ip_key", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_auth_attempts_ip_time", table_name="auth_attempts")
    op.drop_index("ix_auth_attempts_email_time", table_name="auth_attempts")
    op.drop_table("auth_attempts")
    op.drop_index("ix_user_sessions_user_expiry", table_name="user_sessions")
    op.drop_table("user_sessions")
    op.drop_index("uq_users_email_normalized", table_name="users")
    op.drop_column("users", "display_name")
    op.drop_column("users", "password_hash")
    op.drop_column("users", "email")
