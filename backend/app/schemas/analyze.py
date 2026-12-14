"""Responses for the upload and job endpoints."""

from pydantic import BaseModel

from app.schemas.result import AnalysisResult


class CreateResponse(BaseModel):
    """``result`` is filled in only when the answer is ready straight away (HTTP 200)."""

    analysis_id: str
    job_id: str
    access_token: str
    result: AnalysisResult | None = None


class JobStatus(BaseModel):
    status: str
    progress_pct: int
    stage: str
    analysis_id: str
    error_code: str | None = None
