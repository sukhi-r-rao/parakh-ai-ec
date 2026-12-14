"""Background tasks. Names start with ``fast_`` or ``heavy_`` to pick the queue."""

from sqlalchemy.orm import Session

from app.db.session import get_engine
from app.services import analyses, pipeline
from app.services.storage import get_storage
from app.workers.celery_app import celery_app


def _run(analysis_id: str) -> None:
    with Session(get_engine()) as session:
        pipeline.run(session, get_storage(), analysis_id)


@celery_app.task(name="app.workers.tasks.fast_analyze")
def fast_analyze(analysis_id: str) -> None:
    _run(analysis_id)


@celery_app.task(name="app.workers.tasks.heavy_analyze")
def heavy_analyze(analysis_id: str) -> None:
    _run(analysis_id)


@celery_app.task(name="app.workers.tasks.fast_cleanup")
def fast_cleanup() -> int:
    with Session(get_engine()) as session:
        return analyses.delete_expired(session, get_storage())
