from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Query
from sqlalchemy.orm import Session

from app.api.dependencies import AuthenticatedUserId, DatabaseSession
from app.api.error_responses import ERROR_RESPONSES
from app.api.query_params import resolve_date_range
from app.services.report_service import ReportMetric
from app.schemas.dashboard import (
    CashFlowResponse,
    CategoryBreakdownResponse,
    FinancialSummaryResponse,
    MonthlyTrendsResponse,
    SavingsAnalysisResponse,
)
from app.schemas.transaction import TransactionCategory, TransactionType
from app.services import report_service

router = APIRouter(
    prefix="/dashboard",
    tags=["dashboard"],
    responses=ERROR_RESPONSES,
)


def _date_range(
    start_date: date | None,
    end_date: date | None,
) -> tuple[date | None, date | None]:
    return resolve_date_range(start_date=start_date, end_date=end_date)


@router.get(
    "/summary",
    response_model=FinancialSummaryResponse,
    summary="Get dashboard summary",
    description="Summarize completed income and expenses for the authenticated user.",
)
def dashboard_summary(
    db: Session = DatabaseSession,
    user_id: str = AuthenticatedUserId,
    start_date: date | None = Query(None, description="Inclusive start date."),
    end_date: date | None = Query(None, description="Inclusive end date."),
    transaction_type: TransactionType | None = Query(
        None,
        description="Restrict analytics to income or expense transactions.",
    ),
    category: TransactionCategory | None = Query(
        None,
        description="Restrict analytics to one transaction category.",
    ),
) -> FinancialSummaryResponse:
    start_date, end_date = _date_range(start_date, end_date)
    return FinancialSummaryResponse.model_validate(
        report_service.financial_summary(
            db,
            user_id,
            start_date=start_date,
            end_date=end_date,
            transaction_type=transaction_type,
            category=category,
        )
    )


@router.get(
    "/trends",
    response_model=MonthlyTrendsResponse,
    summary="Get monthly trends",
    description="Return monthly income, expenses, cash flow, and metric growth.",
)
def monthly_trends(
    db: Session = DatabaseSession,
    user_id: str = AuthenticatedUserId,
    metric: Annotated[
        ReportMetric,
        Query(description="Metric used for month-over-month growth."),
    ] = "expenses",
    start_date: date | None = Query(None),
    end_date: date | None = Query(None),
    transaction_type: TransactionType | None = Query(None),
    category: TransactionCategory | None = Query(None),
) -> MonthlyTrendsResponse:
    start_date, end_date = _date_range(start_date, end_date)
    return MonthlyTrendsResponse.model_validate(
        report_service.monthly_trends(
            db,
            user_id,
            metric=metric,
            start_date=start_date,
            end_date=end_date,
            transaction_type=transaction_type,
            category=category,
        )
    )


@router.get(
    "/categories",
    response_model=CategoryBreakdownResponse,
    summary="Get category breakdown",
    description="Return completed income or expense totals by category.",
)
def category_breakdown(
    db: Session = DatabaseSession,
    user_id: str = AuthenticatedUserId,
    transaction_type: Annotated[
        Literal["income", "expense"],
        Query(alias="type", description="Category type: income or expense."),
    ] = "expense",
    start_date: date | None = Query(None),
    end_date: date | None = Query(None),
    filter_transaction_type: TransactionType | None = Query(
        None,
        alias="transaction_type",
    ),
    category: TransactionCategory | None = Query(None),
) -> CategoryBreakdownResponse:
    start_date, end_date = _date_range(start_date, end_date)
    return CategoryBreakdownResponse.model_validate(
        report_service.category_breakdown(
            db,
            user_id,
            transaction_type=transaction_type,
            start_date=start_date,
            end_date=end_date,
            filter_transaction_type=filter_transaction_type,
            category=category,
        )
    )


@router.get(
    "/cash-flow",
    response_model=CashFlowResponse,
    summary="Get cash flow analysis",
    description="Return monthly net cash flow and cumulative cash flow.",
)
def cash_flow(
    db: Session = DatabaseSession,
    user_id: str = AuthenticatedUserId,
    start_date: date | None = Query(None),
    end_date: date | None = Query(None),
    transaction_type: TransactionType | None = Query(None),
    category: TransactionCategory | None = Query(None),
) -> CashFlowResponse:
    start_date, end_date = _date_range(start_date, end_date)
    return CashFlowResponse.model_validate(
        report_service.cash_flow_analysis(
            db,
            user_id,
            start_date=start_date,
            end_date=end_date,
            transaction_type=transaction_type,
            category=category,
        )
    )


@router.get(
    "/savings",
    response_model=SavingsAnalysisResponse,
    summary="Get savings analysis",
    description="Return total savings, savings rate, and monthly savings measures.",
)
def savings(
    db: Session = DatabaseSession,
    user_id: str = AuthenticatedUserId,
    start_date: date | None = Query(None),
    end_date: date | None = Query(None),
    transaction_type: TransactionType | None = Query(None),
    category: TransactionCategory | None = Query(None),
) -> SavingsAnalysisResponse:
    start_date, end_date = _date_range(start_date, end_date)
    return SavingsAnalysisResponse.model_validate(
        report_service.savings_analysis(
            db,
            user_id,
            start_date=start_date,
            end_date=end_date,
            transaction_type=transaction_type,
            category=category,
        )
    )
