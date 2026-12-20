from fastapi import APIRouter
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.dependencies import DatabaseSession
from app.api.error_responses import ERROR_RESPONSES
from app.schemas.dashboard import DatabaseHealthResponse, HealthResponse

router = APIRouter(
    prefix="/health",
    tags=["health"],
    responses=ERROR_RESPONSES,
)


@router.get(
    "",
    response_model=HealthResponse,
    summary="Check application health",
    description="Return application process health without requiring a database query.",
)
def application_health() -> HealthResponse:
    return HealthResponse(status="ok", service="finsight-api")


@router.get(
    "/database",
    response_model=DatabaseHealthResponse,
    summary="Check database health",
    description="Check connectivity to the configured PostgreSQL database.",
)
def database_health(db: Session = DatabaseSession) -> DatabaseHealthResponse:
    database = db.get_bind().dialect.name
    version_query = (
        "SELECT version()"
        if database == "postgresql"
        else "SELECT sqlite_version()"
        if database == "sqlite"
        else "SELECT 1"
    )
    version = str(db.execute(text(version_query)).scalar_one())
    return DatabaseHealthResponse(
        status="ok",
        database=database,
        server_version=version.split(",", maxsplit=1)[0],
    )
