from datetime import date
from math import ceil

from fastapi import APIRouter, Query, Response
from sqlalchemy.orm import Session

from app.api.dependencies import AuthenticatedUserId, DatabaseSession
from app.api.error_responses import ERROR_RESPONSES
from app.api.query_params import resolve_date_range
from app.core.exceptions import APIException
from app.models import Transaction
from app.schemas.transaction import (
    SortOrder,
    TransactionCreate,
    TransactionCategory,
    TransactionListResponse,
    TransactionResponse,
    TransactionSortField,
    TransactionType,
    TransactionUpdate,
)
from app.services import transaction_service

router = APIRouter(
    prefix="/transactions",
    tags=["transactions"],
    responses=ERROR_RESPONSES,
)


def _transaction_response(transaction: Transaction) -> TransactionResponse:
    return TransactionResponse.model_validate(transaction)


@router.get(
    "",
    response_model=TransactionListResponse,
    summary="List transactions",
    description=(
        "Return the authenticated user's transactions with filters, "
        "sorting, and bounded pagination. Amounts are integer cents."
    ),
)
def list_transactions(
    response: Response,
    db: Session = DatabaseSession,
    user_id: str = AuthenticatedUserId,
    start_date: date | None = Query(None, description="Inclusive start date."),
    end_date: date | None = Query(None, description="Inclusive end date."),
    month: int | None = Query(None, ge=1, le=12, description="Calendar month; requires year."),
    year: int | None = Query(None, ge=1900, le=2100, description="Calendar year; requires month."),
    transaction_type: TransactionType | None = Query(
        None,
        alias="type",
        description="Only income or expense transactions.",
    ),
    category: TransactionCategory | None = Query(None),
    min_amount_cents: int | None = Query(None, ge=0),
    max_amount_cents: int | None = Query(None, ge=0),
    search: str | None = Query(None, min_length=1, max_length=200),
    sort_by: TransactionSortField = Query("transaction_date"),
    sort_order: SortOrder = Query("desc"),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
) -> TransactionListResponse:
    start_date, end_date = resolve_date_range(
        start_date=start_date,
        end_date=end_date,
        month=month,
        year=year,
    )
    if (
        min_amount_cents is not None
        and max_amount_cents is not None
        and min_amount_cents > max_amount_cents
    ):
        raise APIException(
            status_code=422,
            code="invalid_amount_range",
            message="min_amount_cents cannot exceed max_amount_cents.",
        )

    transactions, total = transaction_service.get_user_transactions_page(
        db,
        user_id,
        start_date=start_date,
        end_date=end_date,
        category=category,
        transaction_type=transaction_type,
        min_amount_cents=min_amount_cents,
        max_amount_cents=max_amount_cents,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )
    total_pages = ceil(total / page_size) if total else 0
    response.headers["X-Total-Count"] = str(total)
    return TransactionListResponse(
        items=[_transaction_response(item) for item in transactions],
        page=page,
        page_size=page_size,
        total_items=total,
        total_pages=total_pages,
    )


@router.post(
    "",
    response_model=TransactionResponse,
    status_code=201,
    summary="Create a transaction",
    description=(
        "Create a validated transaction for the authenticated user. "
        "The server assigns the transaction ID and user scope."
    ),
)
def create_transaction(
    values: TransactionCreate,
    db: Session = DatabaseSession,
    user_id: str = AuthenticatedUserId,
) -> TransactionResponse:
    try:
        transaction = transaction_service.create_transaction(
            db,
            user_id,
            values.model_dump(mode="python"),
        )
    except ValueError as error:
        raise APIException(
            422,
            "invalid_transaction",
            "Transaction data is invalid.",
        ) from error
    return _transaction_response(transaction)


@router.get(
    "/{transaction_id}",
    response_model=TransactionResponse,
    summary="Get a transaction",
    description="Return one transaction belonging to the authenticated user.",
)
def get_transaction(
    transaction_id: str,
    db: Session = DatabaseSession,
    user_id: str = AuthenticatedUserId,
) -> TransactionResponse:
    transaction = transaction_service.get_transaction(db, user_id, transaction_id)
    if transaction is None:
        raise APIException(404, "transaction_not_found", "Transaction not found.")
    return _transaction_response(transaction)


@router.patch(
    "/{transaction_id}",
    response_model=TransactionResponse,
    summary="Update a transaction",
    description="Update editable fields on a transaction owned by the current user.",
)
def update_transaction(
    transaction_id: str,
    values: TransactionUpdate,
    db: Session = DatabaseSession,
    user_id: str = AuthenticatedUserId,
) -> TransactionResponse:
    try:
        transaction = transaction_service.update_transaction(
            db,
            user_id,
            transaction_id,
            values.model_dump(exclude_unset=True, mode="python"),
        )
    except ValueError as error:
        raise APIException(
            422,
            "invalid_transaction",
            "Transaction data is invalid.",
        ) from error
    if transaction is None:
        raise APIException(404, "transaction_not_found", "Transaction not found.")
    return _transaction_response(transaction)


@router.delete(
    "/{transaction_id}",
    status_code=204,
    summary="Delete a transaction",
    description="Delete a transaction owned by the authenticated user.",
)
def delete_transaction(
    transaction_id: str,
    response: Response,
    db: Session = DatabaseSession,
    user_id: str = AuthenticatedUserId,
) -> Response:
    if not transaction_service.delete_transaction(db, user_id, transaction_id):
        raise APIException(404, "transaction_not_found", "Transaction not found.")
    response.status_code = 204
    return response
