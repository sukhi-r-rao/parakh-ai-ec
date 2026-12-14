"""The one error format used by every endpoint (specification section 15)."""

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class ErrorCode(StrEnum):
    """Every error code the API may return."""

    INVALID_INPUT = "INVALID_INPUT"
    TEXT_TOO_SHORT = "TEXT_TOO_SHORT"
    DURATION_OUT_OF_RANGE = "DURATION_OUT_OF_RANGE"
    CORRUPT_FILE = "CORRUPT_FILE"
    UNAUTHORIZED = "UNAUTHORIZED"
    FORBIDDEN = "FORBIDDEN"
    NOT_FOUND = "NOT_FOUND"
    FILE_TOO_LARGE = "FILE_TOO_LARGE"
    UNSUPPORTED_FORMAT = "UNSUPPORTED_FORMAT"
    MIME_MISMATCH = "MIME_MISMATCH"
    RATE_LIMITED = "RATE_LIMITED"
    INTERNAL_ERROR = "INTERNAL_ERROR"
    SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE"


STATUS_BY_CODE: dict[ErrorCode, int] = {
    ErrorCode.INVALID_INPUT: 400,
    ErrorCode.TEXT_TOO_SHORT: 400,
    ErrorCode.DURATION_OUT_OF_RANGE: 400,
    ErrorCode.CORRUPT_FILE: 400,
    ErrorCode.UNAUTHORIZED: 401,
    ErrorCode.FORBIDDEN: 403,
    ErrorCode.NOT_FOUND: 404,
    ErrorCode.FILE_TOO_LARGE: 413,
    ErrorCode.UNSUPPORTED_FORMAT: 415,
    ErrorCode.MIME_MISMATCH: 415,
    ErrorCode.RATE_LIMITED: 429,
    ErrorCode.INTERNAL_ERROR: 500,
    ErrorCode.SERVICE_UNAVAILABLE: 503,
}


class ErrorBody(BaseModel):
    """Contents of the ``error`` key."""

    code: ErrorCode
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    """Top-level error response."""

    error: ErrorBody


class AppError(Exception):
    """Raise anywhere in a request to return a formatted error."""

    def __init__(
        self,
        code: ErrorCode,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}
        self.status_code = STATUS_BY_CODE[code]
