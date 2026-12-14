"""Checks behind GET /health. Each check returns True or False and never raises."""

import logging

from redis import Redis
from sqlalchemy import text

from app.config import get_settings
from app.db.session import get_engine
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


def check_database() -> bool:
    """Run a trivial query."""
    try:
        with get_engine().connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception:
        logger.warning("Database health check failed", exc_info=True)
        return False


def check_redis() -> bool:
    """Ping Redis."""
    settings = get_settings()
    try:
        client = Redis.from_url(
            settings.redis_url,
            socket_connect_timeout=settings.health_timeout_seconds,
            socket_timeout=settings.health_timeout_seconds,
        )
        with client:
            return bool(client.ping())
    except Exception:
        logger.warning("Redis health check failed", exc_info=True)
        return False


def check_workers() -> set[str]:
    """Return the names of the worker queues that answer a ping.

    Workers are started with ``-n fast@host`` and ``-n heavy@host``.
    """
    try:
        inspector = celery_app.control.inspect(
            timeout=get_settings().health_timeout_seconds, limit=2
        )
        replies = inspector.ping() or {}
        return {node.split("@", 1)[0] for node in replies}
    except Exception:
        logger.warning("Worker health check failed", exc_info=True)
        return set()
