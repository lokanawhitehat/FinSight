from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base
from app.utils.data_processing import (
    EXPENSE_CATEGORIES,
    INCOME_CATEGORIES,
    TRANSACTION_STATUSES,
)

_INCOME_VALUES = ", ".join(f"'{category}'" for category in INCOME_CATEGORIES)
_EXPENSE_VALUES = ", ".join(f"'{category}'" for category in EXPENSE_CATEGORIES)
_STATUS_VALUES = ", ".join(f"'{status}'" for status in TRANSACTION_STATUSES)


class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (
        CheckConstraint(
            "transaction_type IN ('income', 'expense')",
            name="ck_transactions_type",
        ),
        CheckConstraint(
            f"(transaction_type = 'income' AND category IN ({_INCOME_VALUES})) OR "
            f"(transaction_type = 'expense' AND category IN ({_EXPENSE_VALUES}))",
            name="ck_transactions_category_matches_type",
        ),
        CheckConstraint(
            f"transaction_status IN ({_STATUS_VALUES})",
            name="ck_transactions_status",
        ),
        CheckConstraint("amount_cents > 0", name="ck_transactions_positive_amount"),
        CheckConstraint(
            "length(currency) = 3 AND currency = upper(currency)",
            name="ck_transactions_currency_code",
        ),
        Index(
            "ix_transactions_user_date",
            "user_id",
            "transaction_date",
        ),
        Index(
            "ix_transactions_user_type_date",
            "user_id",
            "transaction_type",
            "transaction_date",
        ),
        Index(
            "ix_transactions_user_category",
            "user_id",
            "category",
        ),
    )

    transaction_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
    )
    transaction_date: Mapped[date] = mapped_column(Date, nullable=False)
    transaction_type: Mapped[str] = mapped_column(String(16), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    subcategory: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="Unspecified",
        server_default="Unspecified",
    )
    description: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        default="No description",
        server_default="No description",
    )
    amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    payment_method: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="Unspecified",
        server_default="Unspecified",
    )
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    transaction_status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default="completed",
        server_default="completed",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    user: Mapped["User"] = relationship(back_populates="transactions")
