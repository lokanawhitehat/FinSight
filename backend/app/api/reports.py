from datetime import date

from fastapi import APIRouter, Query
from sqlalchemy.orm import Session

from app.api.dependencies import AuthenticatedUserId, DatabaseSession
from app.api.error_responses import ERROR_RESPONSES
from app.api.query_params import resolve_date_range
from app.schemas.dashboard import FinancialReportResponse
from app.schemas.transaction import TransactionCategory, TransactionType
from app.services import report_service

router = APIRouter(
    prefix="/reports",
    tags=["reports"],
    responses=ERROR_RESPONSES,
)


@router.get(
    "/summary",
    response_model=FinancialReportResponse,
    summary="Get financial report summary",
    description="Return a timestamped financial summary for the requested period.",
)
def report_summary(
    db: Session = DatabaseSession,
    user_id: str = AuthenticatedUserId,
    start_date: date | None = Query(None, description="Inclusive start date."),
    end_date: date | None = Query(None, description="Inclusive end date."),
    transaction_type: TransactionType | None = Query(None),
    category: TransactionCategory | None = Query(None),
) -> FinancialReportResponse:
    start_date, end_date = resolve_date_range(
        start_date=start_date,
        end_date=end_date,
    )
    return FinancialReportResponse.model_validate(
        report_service.financial_report_summary(
            db,
            user_id,
            start_date=start_date,
            end_date=end_date,
            transaction_type=transaction_type,
            category=category,
        )
    )
