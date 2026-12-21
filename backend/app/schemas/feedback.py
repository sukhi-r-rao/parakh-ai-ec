"""Feedback on a result, and the admin's review queue."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.db.models import FeedbackStatus


class FeedbackIn(BaseModel):
    verdict: Literal["wrong", "right"]
    comment: str | None = Field(default=None, max_length=1000)
    allow_training: bool = False

    @field_validator("comment")
    @classmethod
    def _tidy(cls, value: str | None) -> str | None:
        return (value or "").strip() or None


class FeedbackItem(BaseModel):
    id: str
    analysis_id: str
    created_at: datetime
    modality: str | None
    overall_label: str | None
    verdict: str
    comment: str | None
    allow_training: bool
    signed_in: bool
    status: FeedbackStatus


class FeedbackPage(BaseModel):
    items: list[FeedbackItem]
    total: int
    page: int
    page_size: int


class StatusChange(BaseModel):
    status: FeedbackStatus


class ModelInfo(BaseModel):
    task: str
    name: str
    version: str
    source: str
    licence: str | None
    revision: str | None
    installed: bool


class AdminStatus(BaseModel):
    models: list[ModelInfo]
    services: dict[str, str]
