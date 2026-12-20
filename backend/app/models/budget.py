from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base
from app.utils.data_processing import EXPENSE_CATEGORIES

_EXPENSE_VALUES = ", ".join(f"'{category}'" for category in EXPENSE_CATEGORIES)


class Budget(Base):
    __tablename__ = "budgets"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "category",
            "period_start",
            name="uq_budgets_user_category_period",
        ),
        CheckConstraint(
            f"category IN ({_EXPENSE_VALUES})",
            name="ck_budgets_expense_category",
        ),
        CheckConstraint("amount_cents >= 0", name="ck_budgets_nonnegative_amount"),
        Index("ix_budgets_user_period", "user_id", "period_start"),
    )

    budget_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
    )
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    user: Mapped["User"] = relationship(back_populates="budgets")
