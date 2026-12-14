"""Liveness endpoint."""

from fastapi import APIRouter

from app.schemas.errors import AppError, ErrorCode, ErrorResponse
from app.schemas.health import Components, HealthResponse, State
from app.services import health

router = APIRouter()


def _state(is_up: bool) -> State:
    return "ok" if is_up else "down"


@router.get(
    "/health",
    response_model=HealthResponse,
    responses={503: {"model": ErrorResponse}},
)
def get_health() -> HealthResponse:
    """Report the state of the API, database, Redis and workers.

    Returns 503 if the database or Redis is down. A missing worker only marks
    the system ``degraded``, because other modalities keep working.
    """
    database_up = health.check_database()
    redis_up = health.check_redis()
    workers = health.check_workers() if redis_up else set()

    components = Components(
        api="ok",
        database=_state(database_up),
        redis=_state(redis_up),
        worker_fast=_state("fast" in workers),
        worker_heavy=_state("heavy" in workers),
    )
    if not (database_up and redis_up):
        raise AppError(
            ErrorCode.SERVICE_UNAVAILABLE,
            "A required service is unavailable. Please try again shortly.",
            {"components": components.model_dump()},
        )
    all_workers_up = {"fast", "heavy"} <= workers
    return HealthResponse(status="ok" if all_workers_up else "degraded", components=components)
