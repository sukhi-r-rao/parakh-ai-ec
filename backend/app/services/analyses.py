"""Creating, reading and deleting analyses."""

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session
from ulid import ULID

from app.config import get_settings
from app.db.models import Analysis, AuditLog, File, FileKind, Job, new_id
from app.schemas.errors import AppError, ErrorCode
from app.schemas.result import AnalysisStatus, Modality
from app.services.storage import Storage


@dataclass(frozen=True)
class Upload:
    """A validated file waiting to be stored."""

    kind: FileKind
    path: Path
    extension: str
    mime: str

    @property
    def size_bytes(self) -> int:
        return self.path.stat().st_size


def sha256_of(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def storage_key(analysis_id: str, kind: str, extension: str) -> str:
    """``<analysis_id>/<kind>/<ulid>.<ext>``. The user's file name is never used."""
    return f"{analysis_id}/{kind}/{ULID()}.{extension}"


def asset_url(analysis_id: str, key: str) -> str:
    return f"/api/v1/analyses/{analysis_id}/assets/{key.rsplit('/', 1)[-1]}"


def create(
    session: Session,
    storage: Storage,
    modality: Modality,
    uploads: list[Upload],
    input_info: dict,
    options: dict,
) -> tuple[Analysis, Job, str]:
    """Store the files and create the queued records. Returns the one-time access token."""
    expires = datetime.now(UTC) + timedelta(hours=get_settings().retention_hours)
    # A signed-in person's result is kept until they delete it; uploaded files still expire.
    user_id = session.info.get("user_id")
    token = secrets.token_urlsafe(32)
    analysis = Analysis(
        id=new_id("an"),
        user_id=user_id,
        modality=modality,
        status=AnalysisStatus.QUEUED,
        access_token_hash=_hash_token(token),
        input_sha256=input_info["sha256"],
        input_size_bytes=input_info["size_bytes"],
        input_duration_s=input_info.get("duration_s"),
        # Held here until the worker replaces it with the full result.
        result_json={"input": input_info, "options": options},
        expires_at=None if user_id else expires,
    )
    job = Job(id=new_id("jb"), analysis_id=analysis.id)
    stored: list[str] = []
    try:
        session.add(analysis)
        session.flush()
        session.add(job)
        for upload in uploads:
            key = storage_key(analysis.id, upload.kind, upload.extension)
            storage.put_file(key, upload.path, upload.mime)
            stored.append(key)
            session.add(
                File(
                    analysis_id=analysis.id,
                    kind=upload.kind,
                    storage_key=key,
                    mime=upload.mime,
                    size_bytes=upload.size_bytes,
                    delete_after=expires,
                )
            )
        session.commit()
    except Exception:
        session.rollback()
        for key in stored:
            storage.delete(key)
        raise
    return analysis, job, token


def require(session: Session, analysis_id: str, token: str | None) -> Analysis:
    """Return the analysis if the token or the signed-in user owns it.

    A wrong or missing token gets the same 404 as a missing analysis, so ids
    cannot be probed.
    """
    analysis = session.get(Analysis, analysis_id)
    if analysis is not None:
        user_id = session.info.get("user_id")
        owner = bool(user_id) and analysis.user_id == user_id
        holder = bool(
            token
            and analysis.access_token_hash
            and hmac.compare_digest(analysis.access_token_hash, _hash_token(token))
        )
        expired = analysis.expires_at is not None and analysis.expires_at <= datetime.now(UTC)
        if (owner or holder) and not expired:
            return analysis
    raise AppError(ErrorCode.NOT_FOUND, "This analysis does not exist or has expired.")


def history(
    session: Session, user_id: str, page: int, page_size: int, modality: Modality | None
) -> tuple[list[Analysis], int]:
    """One page of a user's analyses, newest first, and how many there are."""
    wanted = [Analysis.user_id == user_id]
    if modality:
        wanted.append(Analysis.modality == modality)
    total = session.scalar(select(func.count()).select_from(Analysis).where(*wanted)) or 0
    rows = session.scalars(
        select(Analysis)
        .where(*wanted)
        .order_by(Analysis.created_at.desc(), Analysis.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(rows), total


def files_of(session: Session, analysis_id: str) -> list[File]:
    return list(session.scalars(select(File).where(File.analysis_id == analysis_id)))


def delete(session: Session, storage: Storage, analysis_id: str, actor: str | None) -> None:
    """Remove an analysis, its files and assets, and record that it happened."""
    # The row lock stops a worker from adding assets while we remove them.
    analysis = session.get(Analysis, analysis_id, with_for_update=True)
    if analysis is None:
        return
    for file in files_of(session, analysis_id):
        # If storage fails, the exception leaves the rows in place for a retry.
        storage.delete(file.storage_key)
    session.delete(analysis)
    session.add(AuditLog(actor_id=actor, action="analysis.delete", target_id=analysis_id))
    session.commit()


def delete_expired(session: Session, storage: Storage, now: datetime | None = None) -> int:
    """Delete expired analyses and files past ``delete_after``. Returns items removed."""
    now = now or datetime.now(UTC)
    removed = 0
    for analysis_id in session.scalars(select(Analysis.id).where(Analysis.expires_at <= now)).all():
        delete(session, storage, analysis_id, actor=None)
        removed += 1
    for file in session.scalars(select(File).where(File.delete_after <= now)).all():
        storage.delete(file.storage_key)
        session.delete(file)
        removed += 1
    session.commit()
    return removed
