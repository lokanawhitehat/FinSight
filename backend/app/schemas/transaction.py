from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

TransactionType = Literal["income", "expense"]
TransactionStatus = Literal["completed", "pending", "reversed"]
TransactionCategory = Literal[
    "Salary",
    "Freelance Income",
    "Investments",
    "Rental Income",
    "Other Income",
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
TransactionSortField = Literal[
    "transaction_date",
    "amount_cents",
    "category",
    "transaction_type",
    "transaction_status",
]
SortOrder = Literal["asc", "desc"]


class TransactionResponse(BaseModel):
    transaction_id: str
    transaction_date: date
    transaction_type: TransactionType
    category: TransactionCategory
    subcategory: str
    description: str
    amount_cents: int = Field(ge=1, description="Transaction amount in integer cents.")
    payment_method: str
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    transaction_status: TransactionStatus

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "transaction_id": "txn-000001",
                    "transaction_date": "2025-01-25",
                    "transaction_type": "income",
                    "category": "Salary",
                    "subcategory": "Monthly payroll",
                    "description": "Payroll deposit",
                    "amount_cents": 425000,
                    "payment_method": "Bank Transfer",
                    "currency": "USD",
                    "transaction_status": "completed",
                }
            ]
        },
    )


class TransactionCreate(BaseModel):
    transaction_date: date
    transaction_type: TransactionType
    category: TransactionCategory
    subcategory: str = Field(default="Unspecified", min_length=1, max_length=64)
    description: str = Field(default="No description", min_length=1, max_length=255)
    amount_cents: int = Field(strict=True, ge=1, le=2_147_483_647)
    payment_method: str = Field(default="Unspecified", min_length=1, max_length=64)
    currency: str = Field(default="USD", pattern=r"^[A-Z]{3}$")
    transaction_status: TransactionStatus = "completed"

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_category_for_type(self) -> "TransactionCreate":
        if self.transaction_type == "income" and self.category not in {
            "Salary",
            "Freelance Income",
            "Investments",
            "Rental Income",
            "Other Income",
        }:
            raise ValueError("income transactions require an income category")
        if self.transaction_type == "expense" and self.category not in {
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
        }:
            raise ValueError("expense transactions require an expense category")
        return self


class TransactionUpdate(BaseModel):
    transaction_date: date | None = None
    transaction_type: TransactionType | None = None
    category: TransactionCategory | None = None
    subcategory: str | None = Field(default=None, min_length=1, max_length=64)
    description: str | None = Field(default=None, min_length=1, max_length=255)
    amount_cents: int | None = Field(
        default=None,
        strict=True,
        ge=1,
        le=2_147_483_647,
    )
    payment_method: str | None = Field(default=None, min_length=1, max_length=64)
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    transaction_status: TransactionStatus | None = None

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_fields(self) -> "TransactionUpdate":
        if not self.model_fields_set:
            raise ValueError("at least one transaction field must be provided")
        if any(getattr(self, field) is None for field in self.model_fields_set):
            raise ValueError("transaction fields cannot be null")
        if (
            self.transaction_type == "income"
            and self.category is not None
            and self.category
            not in {
                "Salary",
                "Freelance Income",
                "Investments",
                "Rental Income",
                "Other Income",
            }
        ):
            raise ValueError("income transactions require an income category")
        if (
            self.transaction_type == "expense"
            and self.category is not None
            and self.category
            not in {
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
            }
        ):
            raise ValueError("expense transactions require an expense category")
        return self


class TransactionListResponse(BaseModel):
    items: list[TransactionResponse]
    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=100)
    total_items: int = Field(ge=0)
    total_pages: int = Field(ge=0)


class PaginationQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=25, ge=1, le=100)
