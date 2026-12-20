"""Add verified email state and expiring single-use account tokens.

Revision ID: 0003_email_verification_recovery
Revises: 0002_authentication
"""

from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0003_email_verification_recovery"
down_revision: str | None = "0002_authentication"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.drop_constraint("ck_auth_attempts_action", "auth_attempts", type_="check")
    op.create_check_constraint(
        "ck_auth_attempts_action",
        "auth_attempts",
        "action IN ('login', 'register', 'verify_email', "
        "'resend_verify', 'pw_reset_req', 'pw_reset')",
    )
    op.create_table(
        "auth_tokens",
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("purpose", sa.String(length=32), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "purpose IN ('verify_email', 'password_reset')",
            name="ck_auth_tokens_purpose",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.user_id"],
            name="fk_auth_tokens_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("token_hash", name="pk_auth_tokens"),
    )
    op.create_index(
        "ix_auth_tokens_user_purpose",
        "auth_tokens",
        ["user_id", "purpose", "expires_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_auth_tokens_user_purpose", table_name="auth_tokens")
    op.drop_table("auth_tokens")
    op.execute(
        "DELETE FROM auth_attempts WHERE action NOT IN ('login', 'register')"
    )
    op.drop_constraint("ck_auth_attempts_action", "auth_attempts", type_="check")
    op.create_check_constraint(
        "ck_auth_attempts_action",
        "auth_attempts",
        "action IN ('login', 'register')",
    )
    op.drop_column("users", "email_verified_at")
