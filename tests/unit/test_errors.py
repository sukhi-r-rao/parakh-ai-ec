from app.schemas.errors import STATUS_BY_CODE, AppError, ErrorCode


def test_errors_every_code_has_a_status() -> None:
    assert set(STATUS_BY_CODE) == set(ErrorCode)


def test_errors_app_error_carries_status_and_details() -> None:
    error = AppError(ErrorCode.FILE_TOO_LARGE, "Too big.", {"max_bytes": 1})
    assert error.status_code == 413
    assert error.details == {"max_bytes": 1}
