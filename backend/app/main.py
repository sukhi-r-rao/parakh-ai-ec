"""FastAPI application factory."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from starlette.exceptions import HTTPException

from app.api.v1 import admin, analyses, analyze, auth, health, jobs, limits
from app.config import Settings, get_settings
from app.ratelimit import limiter
from app.schemas.errors import AppError, ErrorBody, ErrorCode, ErrorResponse

logger = logging.getLogger(__name__)


def _error(status: int, code: ErrorCode, message: str, details: dict | None = None) -> JSONResponse:
    body = ErrorResponse(error=ErrorBody(code=code, message=message, details=details or {}))
    return JSONResponse(status_code=status, content=body.model_dump(mode="json"))


async def _app_error(_: Request, exc: AppError) -> JSONResponse:
    return _error(exc.status_code, exc.code, exc.message, exc.details)


async def _validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    # Only field locations are returned. Submitted values are never echoed or logged.
    fields = [".".join(str(part) for part in error["loc"]) for error in exc.errors()]
    return _error(400, ErrorCode.INVALID_INPUT, "The request is not valid.", {"fields": fields})


async def _http_error(_: Request, exc: HTTPException) -> JSONResponse:
    code = ErrorCode.NOT_FOUND if exc.status_code == 404 else ErrorCode.INVALID_INPUT
    return _error(exc.status_code, code, str(exc.detail))


async def _rate_limited(_: Request, exc: RateLimitExceeded) -> JSONResponse:
    message = "Too many requests from this address. Please try again later."
    return _error(429, ErrorCode.RATE_LIMITED, message, {"limit": str(exc.detail)})


async def _unexpected_error(_: Request, exc: Exception) -> JSONResponse:
    logger.error("Unhandled error", exc_info=exc)
    return _error(500, ErrorCode.INTERNAL_ERROR, "Something went wrong on our side.")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the application. API docs are available only in development."""
    settings = settings or get_settings()
    docs_enabled = settings.environment == "development"
    app = FastAPI(
        title="Parakh AI API",
        version="0.1.0",
        docs_url="/api/docs" if docs_enabled else None,
        redoc_url=None,
        openapi_url="/api/openapi.json" if docs_enabled else None,
    )
    app.add_exception_handler(AppError, _app_error)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, _validation_error)  # type: ignore[arg-type]
    app.add_exception_handler(HTTPException, _http_error)  # type: ignore[arg-type]
    app.add_exception_handler(RateLimitExceeded, _rate_limited)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, _unexpected_error)
    app.state.limiter = limiter
    for module in (health, limits, analyze, jobs, analyses, auth, admin):
        app.include_router(module.router, prefix="/api/v1")
    return app


app = create_app()
