"""The admin page's data: review queue, model versions, service health."""

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import identify
from app.db.models import FeedbackStatus
from app.db.session import get_session
from app.schemas.errors import ErrorResponse
from app.schemas.feedback import AdminStatus, FeedbackPage, StatusChange
from app.services import feedback, health, registry

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(identify)],
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)


def _admin(session: Session = Depends(get_session)) -> None:
    feedback.require_admin(session)


@router.get("/feedback", response_model=FeedbackPage, dependencies=[Depends(_admin)])
def list_feedback(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status: FeedbackStatus | None = None,
    verdict: str | None = Query(default=None, pattern="^(wrong|right)$"),
    modality: str | None = Query(default=None, pattern="^(image|audio|voice_check|video|text)$"),
    session: Session = Depends(get_session),
) -> FeedbackPage:
    items, total = feedback.queue(session, page, page_size, status, verdict, modality)
    return FeedbackPage(items=items, total=total, page=page, page_size=page_size)


@router.patch("/feedback/{feedback_id}", status_code=204, dependencies=[Depends(_admin)])
def change_status(
    feedback_id: str, body: StatusChange, session: Session = Depends(get_session)
) -> Response:
    feedback.set_status(session, feedback_id, body.status)
    return Response(status_code=204)


@router.get("/status", response_model=AdminStatus, dependencies=[Depends(_admin)])
def get_status() -> AdminStatus:
    workers = health.check_workers() if health.check_redis() else set()
    services = {
        "database": "ok" if health.check_database() else "down",
        "redis": "ok" if health.check_redis() else "down",
        "worker_fast": "ok" if "fast" in workers else "down",
        "worker_heavy": "ok" if "heavy" in workers else "down",
    }
    return AdminStatus(models=registry.models(), services=services)
