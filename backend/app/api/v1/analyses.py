"""Reading and deleting results. Every route checks ownership."""

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import identify
from app.db.session import get_session
from app.ratelimit import feedback_limit
from app.schemas.errors import AppError, ErrorCode, ErrorResponse
from app.schemas.feedback import FeedbackIn
from app.schemas.history import History, HistoryItem
from app.schemas.result import AnalysisResult, AnalysisStatus, Modality
from app.services import analyses, feedback, report
from app.services.storage import Storage, get_storage

router = APIRouter(
    prefix="/analyses",
    responses={404: {"model": ErrorResponse}},
    dependencies=[Depends(identify)],
)


@router.get("", response_model=History)
def list_analyses(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    modality: Modality | None = None,
    session: Session = Depends(get_session),
) -> History:
    """The signed-in user's past checks, newest first."""
    user_id = session.info.get("user_id")
    if not user_id:
        raise AppError(ErrorCode.UNAUTHORIZED, "Sign in to see your history.")
    rows, total = analyses.history(session, user_id, page, page_size, modality)
    items = [
        HistoryItem(
            analysis_id=row.id,
            created_at=row.created_at,
            modality=row.modality,
            filename=(row.result_json or {}).get("input", {}).get("filename_display", ""),
            status=row.status,
            label=row.overall_label,
        )
        for row in rows
    ]
    return History(items=items, total=total, page=page, page_size=page_size)


@router.get("/{analysis_id}", response_model=AnalysisResult)
def get_analysis(
    analysis_id: str,
    x_analysis_token: str | None = Header(default=None),
    session: Session = Depends(get_session),
) -> AnalysisResult:
    analysis = analyses.require(session, analysis_id, x_analysis_token)
    if analysis.status not in (AnalysisStatus.COMPLETE, AnalysisStatus.FAILED):
        raise AppError(ErrorCode.NOT_FOUND, "The result is not ready yet.")
    return AnalysisResult.model_validate(analysis.result_json)


@router.get("/{analysis_id}/assets/{name}", response_class=StreamingResponse)
def get_asset(
    analysis_id: str,
    name: str,
    x_analysis_token: str | None = Header(default=None),
    session: Session = Depends(get_session),
    storage: Storage = Depends(get_storage),
) -> StreamingResponse:
    analyses.require(session, analysis_id, x_analysis_token)
    for file in analyses.files_of(session, analysis_id):
        if file.storage_key.rsplit("/", 1)[-1] == name:
            return StreamingResponse(
                storage.stream(file.storage_key),
                media_type=file.mime,
                headers={"Cache-Control": "private, no-store"},
            )
    raise AppError(ErrorCode.NOT_FOUND, "This file does not exist or has been deleted.")


@router.delete("/{analysis_id}", status_code=204)
def delete_analysis(
    analysis_id: str,
    x_analysis_token: str | None = Header(default=None),
    session: Session = Depends(get_session),
    storage: Storage = Depends(get_storage),
) -> Response:
    """Delete the record, files and assets. Also cancels a queued or running job."""
    analyses.require(session, analysis_id, x_analysis_token)
    analyses.delete(session, storage, analysis_id, actor=None)
    return Response(status_code=204)


@router.get(
    "/{analysis_id}/report",
    response_class=Response,
    responses={200: {"content": {"application/pdf": {}}}},
)
def get_report(
    analysis_id: str,
    x_analysis_token: str | None = Header(default=None),
    session: Session = Depends(get_session),
    storage: Storage = Depends(get_storage),
) -> Response:
    """The result as a PDF."""
    analysis = analyses.require(session, analysis_id, x_analysis_token)
    if analysis.status not in (AnalysisStatus.COMPLETE, AnalysisStatus.FAILED):
        raise AppError(ErrorCode.NOT_FOUND, "The result is not ready yet.")
    return Response(
        report.render(session, storage, analysis),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="parakh-report-{analysis.id}.pdf"',
            "Cache-Control": "private, no-store",
        },
    )


@router.post("/{analysis_id}/feedback", status_code=204)
@feedback_limit
def send_feedback(
    request: Request,
    analysis_id: str,
    body: FeedbackIn,
    x_analysis_token: str | None = Header(default=None),
    session: Session = Depends(get_session),
) -> Response:
    """Tell us a result was wrong (or right). Only the owner can."""
    feedback.add(session, analyses.require(session, analysis_id, x_analysis_token), body)
    return Response(status_code=204)
