from datetime import date

from fastapi import APIRouter, Query
from sqlalchemy.orm import Session

from app.api.dependencies import AuthenticatedUserId, DatabaseSession
from app.api.error_responses import ERROR_RESPONSES
from app.api.query_params import resolve_date_range
from app.schemas.dashboard import CategoryBreakdownResponse
from app.schemas.transaction import TransactionCategory, TransactionType
from app.services import report_service

router = APIRouter(
    prefix="/income",
    tags=["income"],
    responses=ERROR_RESPONSES,
)


@router.get(
    "/breakdown",
    response_model=CategoryBreakdownResponse,
    summary="Get income breakdown",
    description="Return completed income totals by category for the authenticated user.",
)
def income_breakdown(
    db: Session = DatabaseSession,
    user_id: str = AuthenticatedUserId,
    start_date: date | None = Query(None, description="Inclusive start date."),
    end_date: date | None = Query(None, description="Inclusive end date."),
    transaction_type: TransactionType | None = Query(None),
    category: TransactionCategory | None = Query(None),
) -> CategoryBreakdownResponse:
    start_date, end_date = resolve_date_range(
        start_date=start_date,
        end_date=end_date,
    )
    return CategoryBreakdownResponse.model_validate(
        report_service.category_breakdown(
            db,
            user_id,
            transaction_type="income",
            start_date=start_date,
            end_date=end_date,
            filter_transaction_type=transaction_type,
            category=category,
        )
    )
