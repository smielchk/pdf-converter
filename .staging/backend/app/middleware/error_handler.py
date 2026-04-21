"""
Global exception handler — maps application errors to JSON responses.
"""
from __future__ import annotations

import logging
import traceback

from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.exceptions import (
    AppError,
    ConversionError,
    FileExpiredError,
    FileTooLargeError,
    InvalidFileError,
    RateLimitError,
    TaskNotFoundError,
)

logger = logging.getLogger(__name__)

# Mapping: exception class → (HTTP status code, default error code)
_EXCEPTION_MAP: dict[type[AppError], tuple[int, str]] = {
    InvalidFileError: (400, "INVALID_FILE_TYPE"),
    FileTooLargeError: (400, "FILE_TOO_LARGE"),
    TaskNotFoundError: (404, "TASK_NOT_FOUND"),
    FileExpiredError: (410, "FILE_EXPIRED"),
    ConversionError: (500, "CONVERSION_FAILED"),
    RateLimitError: (429, "RATE_LIMITED"),
}


async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch-all handler registered on the FastAPI app."""

    if isinstance(exc, AppError):
        status_code, error_code = _EXCEPTION_MAP.get(
            type(exc), (500, "INTERNAL_ERROR")
        )
        logger.warning(
            "AppError [%s] %s — %s %s",
            error_code,
            exc.message,
            request.method,
            request.url.path,
        )
        return JSONResponse(
            status_code=status_code,
            content={
                "error": {
                    "code": error_code,
                    "message": exc.message,
                    "details": None,
                }
            },
        )

    # Unhandled exceptions
    logger.error(
        "Unhandled exception on %s %s:\n%s",
        request.method,
        request.url.path,
        traceback.format_exc(),
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred",
                "details": None,
            }
        },
    )


def register_exception_handlers(app) -> None:
    """Wire all known exception types + catch-all to the FastAPI app."""
    for exc_cls in _EXCEPTION_MAP:
        app.add_exception_handler(exc_cls, global_exception_handler)
    app.add_exception_handler(Exception, global_exception_handler)
