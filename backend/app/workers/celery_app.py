"""Celery application with two queues: ``fast`` (text, image) and ``heavy`` (audio, video)."""

from celery import Celery

from app.config import get_settings

celery_app = Celery("parakh", broker=get_settings().redis_url, include=["app.workers.tasks"])
celery_app.conf.update(
    task_default_queue="fast",
    task_routes={
        "app.workers.tasks.fast_*": {"queue": "fast"},
        "app.workers.tasks.heavy_*": {"queue": "heavy"},
    },
    broker_connection_retry_on_startup=True,
    # Fail quickly when Redis is down instead of blocking the caller.
    broker_transport_options={"socket_connect_timeout": 2, "socket_timeout": 5},
    task_ignore_result=True,
    timezone="UTC",
    beat_schedule={
        # Specification section 16: delete expired files every 15 minutes.
        "delete-expired": {"task": "app.workers.tasks.fast_cleanup", "schedule": 15 * 60},
    },
)
