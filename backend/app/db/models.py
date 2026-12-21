"""Database tables (specification section 16).

All ids are ULIDs stored as text with a type prefix. All timestamps are UTC.
"""

from collections.abc import Callable
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    MetaData,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from ulid import ULID


def new_id(prefix: str) -> str:
    """Return a new prefixed ULID, for example ``an_01J9Z6K3...``."""
    return f"{prefix}_{ULID()}"


def _default_id(prefix: str) -> Callable[[], str]:
    return lambda: new_id(prefix)


class UserRole(StrEnum):
    USER = "user"
    ADMIN = "admin"


class Source(StrEnum):
    WEB = "web"
    TELEGRAM = "telegram"
    WHATSAPP = "whatsapp"
    API = "api"


class FileKind(StrEnum):
    INPUT = "input"
    REFERENCE = "reference"
    HEATMAP = "heatmap"
    SPECTROGRAM = "spectrogram"
    FRAME = "frame"
    REPORT = "report"


class FeedbackStatus(StrEnum):
    NEW = "new"
    REVIEWED = "reviewed"
    ADDED_TO_DATASET = "added_to_dataset"
    DISMISSED = "dismissed"


def _one_of(column: str, values: type[StrEnum]) -> CheckConstraint:
    allowed = ", ".join(f"'{value.value}'" for value in values)
    return CheckConstraint(f"{column} IN ({allowed})", name=f"{column}_allowed")


class Base(DeclarativeBase):
    """Base class with predictable constraint names for migrations."""

    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_name)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )
    type_annotation_map = {str: Text, datetime: DateTime(timezone=True)}


class CreatedAt:
    """Adds a ``created_at`` column filled in by the database."""

    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class User(CreatedAt, Base):
    __tablename__ = "users"
    __table_args__ = (_one_of("role", UserRole),)

    id: Mapped[str] = mapped_column(primary_key=True, default=_default_id("us"))
    email: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]
    role: Mapped[str] = mapped_column(default=UserRole.USER)
    deleted_at: Mapped[datetime | None]


class Analysis(CreatedAt, Base):
    __tablename__ = "analyses"
    __table_args__ = (_one_of("source", Source),)

    id: Mapped[str] = mapped_column(primary_key=True, default=_default_id("an"))
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    access_token_hash: Mapped[str | None]
    modality: Mapped[str]
    status: Mapped[str]
    overall_label: Mapped[str | None]
    result_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    input_sha256: Mapped[str | None]
    input_size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    input_duration_s: Mapped[float | None]
    source: Mapped[str] = mapped_column(default=Source.WEB)
    completed_at: Mapped[datetime | None]
    expires_at: Mapped[datetime | None]


Index("ix_analyses_user_id_created_at", Analysis.user_id, Analysis.created_at.desc())
Index("ix_analyses_expires_at", Analysis.expires_at)


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[str] = mapped_column(primary_key=True, default=_default_id("jb"))
    analysis_id: Mapped[str] = mapped_column(ForeignKey("analyses.id", ondelete="CASCADE"))
    celery_task_id: Mapped[str | None]
    stage: Mapped[str] = mapped_column(default="queued")
    progress_pct: Mapped[int] = mapped_column(default=0)
    error_code: Mapped[str | None]
    started_at: Mapped[datetime | None]
    finished_at: Mapped[datetime | None]


class File(CreatedAt, Base):
    __tablename__ = "files"
    __table_args__ = (_one_of("kind", FileKind),)

    id: Mapped[str] = mapped_column(primary_key=True, default=_default_id("fi"))
    analysis_id: Mapped[str] = mapped_column(ForeignKey("analyses.id", ondelete="CASCADE"))
    kind: Mapped[str]
    storage_key: Mapped[str] = mapped_column(unique=True)
    mime: Mapped[str]
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    delete_after: Mapped[datetime | None]


Index("ix_files_delete_after", File.delete_after)


class Feedback(CreatedAt, Base):
    __tablename__ = "feedback"
    __table_args__ = (_one_of("status", FeedbackStatus),)

    id: Mapped[str] = mapped_column(primary_key=True, default=_default_id("fb"))
    analysis_id: Mapped[str] = mapped_column(ForeignKey("analyses.id", ondelete="CASCADE"))
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    verdict: Mapped[str]
    comment: Mapped[str | None]
    # Ticked by the person: may Parakh AI use the file to improve detection? Off by default.
    allow_training: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    status: Mapped[str] = mapped_column(default=FeedbackStatus.NEW)


Index("ix_feedback_status", Feedback.status)


class ModelVersion(CreatedAt, Base):
    """The ``models`` table: one row per registered detector bundle."""

    __tablename__ = "models"

    id: Mapped[str] = mapped_column(primary_key=True, default=_default_id("md"))
    detector: Mapped[str]
    name: Mapped[str]
    version: Mapped[str]
    artifact_uri: Mapped[str]
    temperature: Mapped[float | None]
    conformal_qhat: Mapped[float | None]
    alpha: Mapped[float | None]
    ood_threshold: Mapped[float | None]
    metrics_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    active: Mapped[bool] = mapped_column(default=False)


class AuditLog(CreatedAt, Base):
    __tablename__ = "audit_log"

    id: Mapped[str] = mapped_column(primary_key=True, default=_default_id("al"))
    actor_id: Mapped[str | None]
    action: Mapped[str]
    target_id: Mapped[str | None]
