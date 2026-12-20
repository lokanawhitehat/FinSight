from app.schemas.common import ErrorResponse

ERROR_RESPONSES = {
    status_code: {
        "model": ErrorResponse,
        "description": description,
    }
    for status_code, description in (
        (400, "The request could not be processed."),
        (404, "The requested resource was not found."),
        (409, "The request conflicts with persisted data."),
        (422, "Request validation failed."),
        (503, "A required service is unavailable."),
        (500, "An unexpected server error occurred."),
    )
}
