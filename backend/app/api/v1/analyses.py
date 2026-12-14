"""Reading and deleting results. Every route checks ownership."""

from fastapi import APIRouter, Depends, Header, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.schemas.errors import AppError, ErrorCode, ErrorResponse
from app.schemas.result import AnalysisResult, AnalysisStatus
from app.services import analyses
from app.services.storage import Storage, get_storage

router = APIRouter(prefix="/analyses", responses={404: {"model": ErrorResponse}})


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
