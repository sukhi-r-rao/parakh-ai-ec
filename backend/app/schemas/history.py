"""The signed-in user's list of past checks."""

from datetime import datetime

from pydantic import BaseModel

from app.schemas.result import AnalysisStatus, Label, Modality


class HistoryItem(BaseModel):
    analysis_id: str
    created_at: datetime
    modality: Modality
    filename: str
    status: AnalysisStatus
    label: Label | None


class History(BaseModel):
    items: list[HistoryItem]
    total: int
    page: int
    page_size: int
