from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class FinancialSummaryResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "currency": "USD",
                    "total_income_cents": 7443334,
                    "total_expenses_cents": 4796788,
                    "net_savings_cents": 2646546,
                    "savings_rate_percent": "35.56",
                    "average_monthly_income_cents": "620277.83",
                    "average_monthly_expenses_cents": "399732.33",
                    "transaction_count": 416,
                    "highest_spending_category": "Housing",
                }
            ]
        }
    )

    currency: str = Field(pattern=r"^[A-Z]{3}$")
    total_income_cents: int
    total_expenses_cents: int
    net_savings_cents: int
    savings_rate_percent: Decimal | None
    average_monthly_income_cents: Decimal
    average_monthly_expenses_cents: Decimal
    transaction_count: int = Field(ge=0)
    highest_spending_category: str | None


class FinancialReportResponse(FinancialSummaryResponse):
    generated_at: datetime
    period_start: date | None
    period_end: date | None


class CategoryBreakdownItem(BaseModel):
    category: str
    amount_cents: int = Field(ge=0)
    share_percent: Decimal | None


class CategoryBreakdownResponse(BaseModel):
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    transaction_type: Literal["income", "expense"]
    total_cents: int = Field(ge=0)
    items: list[CategoryBreakdownItem]


class MonthlyFinancialTrend(BaseModel):
    month: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    income_cents: int
    expenses_cents: int
    net_cash_flow_cents: int
    growth_percent: Decimal | None


class MonthlyTrendsResponse(BaseModel):
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    metric: Literal["income", "expenses", "net_cash_flow"]
    items: list[MonthlyFinancialTrend]


class MonthlyCashFlow(BaseModel):
    month: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    income_cents: int
    expenses_cents: int
    net_cash_flow_cents: int
    cumulative_net_cash_flow_cents: int


class CashFlowResponse(BaseModel):
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    net_cash_flow_cents: int
    items: list[MonthlyCashFlow]


class MonthlySavings(BaseModel):
    month: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    income_cents: int
    expenses_cents: int
    savings_cents: int
    savings_rate_percent: Decimal | None


class SavingsAnalysisResponse(BaseModel):
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    total_savings_cents: int
    savings_rate_percent: Decimal | None
    items: list[MonthlySavings]


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: str


class DatabaseHealthResponse(BaseModel):
    status: Literal["ok"]
    database: str
    server_version: str
