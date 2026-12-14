"""Sending work to the queues."""

import logging
import time

from app.schemas.errors import AppError, ErrorCode
from app.services import health
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)

_CACHE_SECONDS = 10.0
_cache: tuple[float, set[str]] = (0.0, set())


def _unavailable() -> AppError:
    return AppError(
        ErrorCode.SERVICE_UNAVAILABLE,
        "This type of analysis is temporarily unavailable. Please try again shortly.",
    )


def require_worker(queue: str) -> None:
    """Refuse the upload if no worker serves the queue, so other types keep working."""
    global _cache
    checked_at, workers = _cache
    if queue not in workers or time.monotonic() - checked_at > _CACHE_SECONDS:
        workers = health.check_workers()
        _cache = (time.monotonic(), workers)
    if queue not in workers:
        raise _unavailable()


def dispatch(queue: str, analysis_id: str) -> None:
    try:
        celery_app.send_task(f"app.workers.tasks.{queue}_analyze", args=[analysis_id])
    except Exception as error:
        logger.error("Could not queue analysis %s", analysis_id, exc_info=True)
        raise _unavailable() from error
