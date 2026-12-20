"""Create users, transactions, and budgets tables.

Revision ID: 0001_initial
Revises:
"""

from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

INCOME_CATEGORIES = (
    "Salary",
    "Freelance Income",
    "Investments",
    "Rental Income",
    "Other Income",
)
EXPENSE_CATEGORIES = (
    "Housing",
    "Groceries",
    "Transportation",
    "Utilities",
    "Healthcare",
    "Education",
    "Entertainment",
    "Shopping",
    "Dining",
    "Insurance",
    "Travel",
)


def _quoted(values: tuple[str, ...]) -> str:
    return ", ".join("'" + value.replace("'", "''") + "'" for value in values)


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("user_id", name="pk_users"),
    )
    op.create_table(
        "transactions",
        sa.Column("transaction_id", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("transaction_date", sa.Date(), nullable=False),
        sa.Column("transaction_type", sa.String(length=16), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column(
            "subcategory",
            sa.String(length=64),
            server_default="Unspecified",
            nullable=False,
        ),
        sa.Column(
            "description",
            sa.String(length=255),
            server_default="No description",
            nullable=False,
        ),
        sa.Column("amount_cents", sa.Integer(), nullable=False),
        sa.Column(
            "payment_method",
            sa.String(length=64),
            server_default="Unspecified",
            nullable=False,
        ),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column(
            "transaction_status",
            sa.String(length=16),
            server_default="completed",
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "transaction_type IN ('income', 'expense')",
            name="ck_transactions_type",
        ),
        sa.CheckConstraint(
            "(transaction_type = 'income' AND "
            f"category IN ({_quoted(INCOME_CATEGORIES)})) OR "
            "(transaction_type = 'expense' AND "
            f"category IN ({_quoted(EXPENSE_CATEGORIES)}))",
            name="ck_transactions_category_matches_type",
        ),
        sa.CheckConstraint(
            "transaction_status IN ('completed', 'pending', 'reversed')",
            name="ck_transactions_status",
        ),
        sa.CheckConstraint(
            "amount_cents > 0",
            name="ck_transactions_positive_amount",
        ),
        sa.CheckConstraint(
            "length(currency) = 3 AND currency = upper(currency)",
            name="ck_transactions_currency_code",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.user_id"],
            name="fk_transactions_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "transaction_id",
            name="pk_transactions",
        ),
    )
    op.create_index(
        "ix_transactions_user_date",
        "transactions",
        ["user_id", "transaction_date"],
    )
    op.create_index(
        "ix_transactions_user_type_date",
        "transactions",
        ["user_id", "transaction_type", "transaction_date"],
    )
    op.create_index(
        "ix_transactions_user_category",
        "transactions",
        ["user_id", "category"],
    )
    op.create_table(
        "budgets",
        sa.Column(
            "budget_id",
            sa.Integer(),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("amount_cents", sa.Integer(), nullable=False),
        sa.Column("period_start", sa.Date(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            f"category IN ({_quoted(EXPENSE_CATEGORIES)})",
            name="ck_budgets_expense_category",
        ),
        sa.CheckConstraint(
            "amount_cents >= 0",
            name="ck_budgets_nonnegative_amount",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.user_id"],
            name="fk_budgets_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("budget_id", name="pk_budgets"),
        sa.UniqueConstraint(
            "user_id",
            "category",
            "period_start",
            name="uq_budgets_user_category_period",
        ),
    )
    op.create_index(
        "ix_budgets_user_period",
        "budgets",
        ["user_id", "period_start"],
    )


def downgrade() -> None:
    op.drop_index("ix_budgets_user_period", table_name="budgets")
    op.drop_table("budgets")
    op.drop_index("ix_transactions_user_category", table_name="transactions")
    op.drop_index("ix_transactions_user_type_date", table_name="transactions")
    op.drop_index("ix_transactions_user_date", table_name="transactions")
    op.drop_table("transactions")
    op.drop_table("users")
