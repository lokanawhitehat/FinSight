import logging
import time
from uuid import uuid4

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response

from app.api import auth, budgets, dashboard, expenses, health, income, reports, transactions
from app.core.config import get_settings
from app.core.email import EmailDeliveryError
from app.core.exceptions import APIException
from app.core.logging import configure_logging
from app.schemas.common import ErrorResponse, ValidationIssue

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger("finsight.api")

app = FastAPI(
    title="FinSight API",
    description=(
        "FinSight financial analytics API with authenticated, user-scoped access."
    ),
    version="1.0.0",
    docs_url="/docs",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "X-Request-ID", "X-CSRF-Token"],
)


@app.middleware("http")
async def add_request_context(
    request: Request,
    call_next: RequestResponseEndpoint,
) -> Response:
    started_at = time.perf_counter()
    request_id = uuid4().hex
    request.state.request_id = request_id
    if (
        request.url.path.startswith("/api/v1")
        and request.method in {"POST", "PUT", "PATCH", "DELETE"}
        and request.headers.get("origin") not in settings.cors_origins
    ):
        response = _error_response(
            request,
            status_code=403,
            code="origin_not_allowed",
            message="The request origin is not allowed.",
        )
    else:
        response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    response.headers["X-Permitted-Cross-Domain-Policies"] = "none"
    response.headers["Permissions-Policy"] = (
        "camera=(), microphone=(), geolocation=()"
    )
    if request.url.path not in {"/docs", "/redoc"}:
        response.headers["Content-Security-Policy"] = (
            "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
        )
    if request.url.path.startswith("/api/v1"):
        response.headers["Cache-Control"] = "no-store"
    if settings.app_environment == "production":
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )
    duration_ms = round((time.perf_counter() - started_at) * 1000, 3)
    response.headers["Server-Timing"] = f"app;dur={duration_ms}"
    logger.info(
        "http_request_completed",
        extra={
            "request_id": request_id,
            "method": request.method,
            "status_code": response.status_code,
            "duration_ms": duration_ms,
        },
    )
    return response


def _error_response(
    request: Request,
    *,
    status_code: int,
    code: str,
    message: str,
    details: list[ValidationIssue] | None = None,
) -> JSONResponse:
    response = ErrorResponse(
        error={
            "code": code,
            "message": message,
            "request_id": getattr(request.state, "request_id", None),
            "details": details,
        }
    )
    return JSONResponse(
        status_code=status_code,
        content=response.model_dump(mode="json", exclude_none=True),
        headers={"X-Request-ID": getattr(request.state, "request_id", "")},
    )


@app.exception_handler(APIException)
async def api_exception_handler(
    request: Request,
    exception: APIException,
) -> JSONResponse:
    return _error_response(
        request,
        status_code=exception.status_code,
        code=exception.code,
        message=exception.message,
    )


@app.exception_handler(EmailDeliveryError)
async def email_delivery_exception_handler(
    request: Request,
    _exception: EmailDeliveryError,
) -> JSONResponse:
    logger.warning(
        "email_delivery_failed",
        extra={
            "request_id": getattr(request.state, "request_id", None),
            "error_type": "EmailDeliveryError",
        },
    )
    return _error_response(
        request,
        status_code=503,
        code="email_delivery_unavailable",
        message="Email delivery is temporarily unavailable.",
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exception: RequestValidationError,
) -> JSONResponse:
    details = [
        ValidationIssue(
            field=".".join(str(part) for part in error["loc"]),
            message=error["msg"],
            code=error["type"],
        )
        for error in exception.errors()
    ]
    return _error_response(
        request,
        status_code=422,
        code="validation_error",
        message="One or more request parameters are invalid.",
        details=details,
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(
    request: Request,
    exception: HTTPException,
) -> JSONResponse:
    message = (
        exception.detail
        if isinstance(exception.detail, str)
        else "The request could not be completed."
    )
    return _error_response(
        request,
        status_code=exception.status_code,
        code="http_error",
        message=message,
    )


@app.exception_handler(IntegrityError)
async def integrity_exception_handler(
    request: Request,
    _exception: IntegrityError,
) -> JSONResponse:
    logger.warning(
        "database_integrity_conflict",
        extra={
            "request_id": getattr(request.state, "request_id", None),
            "error_type": "IntegrityError",
        },
    )
    return _error_response(
        request,
        status_code=409,
        code="database_conflict",
        message="The request conflicts with persisted data.",
    )


@app.exception_handler(SQLAlchemyError)
async def database_exception_handler(
    request: Request,
    exception: SQLAlchemyError,
) -> JSONResponse:
    logger.error(
        "database_operation_failed",
        extra={
            "request_id": getattr(request.state, "request_id", None),
            "error_type": type(exception).__name__,
        },
    )
    return _error_response(
        request,
        status_code=503,
        code="database_unavailable",
        message="The database service is temporarily unavailable.",
    )


@app.exception_handler(Exception)
async def unexpected_exception_handler(
    request: Request,
    exception: Exception,
) -> JSONResponse:
    logger.error(
        "unexpected_request_failure",
        extra={
            "request_id": getattr(request.state, "request_id", None),
            "error_type": type(exception).__name__,
        },
    )
    return _error_response(
        request,
        status_code=500,
        code="internal_error",
        message="An unexpected server error occurred.",
    )


api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(health.router)
api_router.include_router(dashboard.router)
api_router.include_router(transactions.router)
api_router.include_router(income.router)
api_router.include_router(expenses.router)
api_router.include_router(budgets.router)
api_router.include_router(reports.router)
app.include_router(api_router)


@app.get("/health", include_in_schema=False)
def legacy_health() -> dict[str, str]:
    return {"status": "ok"}
