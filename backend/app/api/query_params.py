from calendar import monthrange
from datetime import date

from app.core.exceptions import APIException


def resolve_date_range(
    *,
    start_date: date | None,
    end_date: date | None,
    month: int | None = None,
    year: int | None = None,
) -> tuple[date | None, date | None]:
    if month is not None or year is not None:
        if month is None or year is None:
            raise APIException(
                status_code=422,
                code="invalid_date_filter",
                message="Month and year must be provided together.",
            )
        if start_date is not None or end_date is not None:
            raise APIException(
                status_code=422,
                code="conflicting_date_filters",
                message="Use either a month/year or a start/end date range.",
            )
        return (
            date(year, month, 1),
            date(year, month, monthrange(year, month)[1]),
        )

    if start_date is not None and end_date is not None and start_date > end_date:
        raise APIException(
            status_code=422,
            code="invalid_date_range",
            message="start_date must be on or before end_date.",
        )
    return start_date, end_date
