from datetime import date
from decimal import Decimal

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

BudgetCategory = Literal[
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
]


class BudgetCreate(BaseModel):
    category: BudgetCategory
    amount_cents: int = Field(strict=True, ge=0, le=2_147_483_647)
    period_start: date

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_month_start(self) -> "BudgetCreate":
        if self.period_start.day != 1:
            raise ValueError("period_start must be the first day of a month")
        return self


class BudgetUpdate(BaseModel):
    category: BudgetCategory | None = None
    amount_cents: int | None = Field(
        default=None,
        strict=True,
        ge=0,
        le=2_147_483_647,
    )
    period_start: date | None = None

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_fields(self) -> "BudgetUpdate":
        if not self.model_fields_set:
            raise ValueError("at least one budget field must be provided")
        if any(getattr(self, field) is None for field in self.model_fields_set):
            raise ValueError("budget fields cannot be null")
        if self.period_start is not None and self.period_start.day != 1:
            raise ValueError("period_start must be the first day of a month")
        return self


class BudgetResponse(BaseModel):
    budget_id: int
    category: BudgetCategory
    amount_cents: int
    period_start: date

    model_config = ConfigDict(from_attributes=True)


class BudgetListResponse(BaseModel):
    items: list[BudgetResponse]


class BudgetUtilizationItem(BaseModel):
    category: str
    budget_cents: int = Field(ge=0)
    spent_cents: int = Field(ge=0)
    remaining_cents: int
    is_overspent: bool
    utilization_percent: Decimal | None


class BudgetOverviewResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "period_start": "2025-01-01",
                    "currency": "USD",
                    "total_budget_cents": 80000,
                    "total_spent_cents": 65000,
                    "items": [
                        {
                            "category": "Groceries",
                            "budget_cents": 80000,
                            "spent_cents": 65000,
                            "utilization_percent": "81.25",
                        }
                    ],
                }
            ]
        }
    )

    period_start: date
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    total_budget_cents: int = Field(ge=0)
    total_spent_cents: int = Field(ge=0)
    items: list[BudgetUtilizationItem]
