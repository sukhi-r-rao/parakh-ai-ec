"""Feedback from people, and the admin's review queue."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Analysis, Feedback, FeedbackStatus, User, UserRole
from app.schemas.errors import AppError, ErrorCode
from app.schemas.feedback import FeedbackIn, FeedbackItem


def add(session: Session, analysis: Analysis, body: FeedbackIn) -> None:
    session.add(
        Feedback(
            analysis_id=analysis.id,
            user_id=session.info.get("user_id"),
            verdict=body.verdict,
            comment=body.comment,
            allow_training=body.allow_training,
        )
    )
    session.commit()


def require_admin(session: Session) -> User:
    user_id = session.info.get("user_id")
    if not user_id:
        raise AppError(ErrorCode.UNAUTHORIZED, "Sign in to continue.")
    user = session.get(User, user_id)
    if user is None or user.role != UserRole.ADMIN:
        raise AppError(ErrorCode.FORBIDDEN, "This page is for administrators only.")
    return user


def queue(
    session: Session,
    page: int,
    page_size: int,
    status: FeedbackStatus | None,
    verdict: str | None,
    modality: str | None,
) -> tuple[list[FeedbackItem], int]:
    wanted = []
    if status:
        wanted.append(Feedback.status == status)
    if verdict:
        wanted.append(Feedback.verdict == verdict)
    if modality:
        wanted.append(Analysis.modality == modality)
    base = select(Feedback, Analysis).join(Analysis, Analysis.id == Feedback.analysis_id)
    total = (
        session.scalar(
            select(func.count())
            .select_from(Feedback)
            .join(Analysis, Analysis.id == Feedback.analysis_id)
            .where(*wanted)
        )
        or 0
    )
    rows = session.execute(
        base.where(*wanted)
        .order_by(Feedback.created_at.desc(), Feedback.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    items = [
        FeedbackItem(
            id=feedback.id,
            analysis_id=feedback.analysis_id,
            created_at=feedback.created_at,
            modality=analysis.modality,
            overall_label=analysis.overall_label
            or (analysis.result_json or {}).get("overall", {}).get("label"),
            verdict=feedback.verdict,
            comment=feedback.comment,
            allow_training=feedback.allow_training,
            signed_in=feedback.user_id is not None,
            status=feedback.status,
        )
        for feedback, analysis in rows
    ]
    return items, total


def set_status(session: Session, feedback_id: str, status: FeedbackStatus) -> None:
    feedback = session.get(Feedback, feedback_id)
    if feedback is None:
        raise AppError(ErrorCode.NOT_FOUND, "This feedback does not exist.")
    if status == FeedbackStatus.ADDED_TO_DATASET and not feedback.allow_training:
        raise AppError(
            ErrorCode.INVALID_INPUT,
            "The person did not allow their file to be used to improve detection.",
        )
    feedback.status = status
    session.commit()
