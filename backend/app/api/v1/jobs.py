"""Job progress."""

from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session

from app.api.deps import identify
from app.db.models import Job
from app.db.session import get_session
from app.schemas.analyze import JobStatus
from app.schemas.errors import AppError, ErrorCode, ErrorResponse
from app.services import analyses

router = APIRouter(
    dependencies=[Depends(identify)],
)


@router.get("/jobs/{job_id}", response_model=JobStatus, responses={404: {"model": ErrorResponse}})
def get_job(
    job_id: str,
    x_analysis_token: str | None = Header(default=None),
    session: Session = Depends(get_session),
) -> JobStatus:
    job = session.get(Job, job_id)
    if job is None:
        raise AppError(ErrorCode.NOT_FOUND, "This job does not exist or has expired.")
    analysis = analyses.require(session, job.analysis_id, x_analysis_token)
    return JobStatus(
        status=analysis.status,
        progress_pct=job.progress_pct,
        stage=job.stage,
        analysis_id=analysis.id,
        error_code=job.error_code,
    )
