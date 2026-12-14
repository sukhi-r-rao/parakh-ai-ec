"""Runs one queued analysis. Called by the Celery tasks."""

import logging
import time
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import Analysis, File, FileKind, Job
from app.schemas.errors import ErrorCode
from app.schemas.result import (
    AnalysisResult,
    AnalysisStatus,
    InputInfo,
    Modality,
    Overall,
    Provenance,
)
from app.schemas.warnings import WARNING_MESSAGES, WarningCode
from app.services import analyses, mock_detectors
from app.services.storage import Storage
from app.services.summaries import summarise
from ml.common.decision.fusion import fuse, voice_check
from ml.common.decision.labels import Label

logger = logging.getLogger(__name__)

# (stage name, progress percentage), in order (specification section 15).
STAGES = [
    ("decoding", 10),
    ("preprocessing", 25),
    ("detecting", 45),
    ("provenance", 70),
    ("deciding", 80),
    ("reporting", 90),
]


def _detect(modality: str, info: dict, options: dict) -> mock_detectors.MockOutput:
    digest = info["sha256"]
    if modality == Modality.IMAGE:
        warnings = [WarningCode.GRAYSCALE_CONVERTED] if options["grayscale"] else []
        return mock_detectors.image(digest, options["width"], options["height"], warnings)
    if modality == Modality.AUDIO:
        return mock_detectors.audio(digest, info["duration_s"])
    if modality == Modality.VOICE_CHECK:
        return mock_detectors.voice_check(digest, options["reference_sha256"], info["duration_s"])
    if modality == Modality.VIDEO:
        return mock_detectors.video(
            digest, info["duration_s"], options["width"], options["height"], options["has_audio"]
        )
    return mock_detectors.text(digest)


def _decide(modality: str, output: mock_detectors.MockOutput) -> Overall:
    findings = output.findings
    if modality == Modality.VOICE_CHECK:
        label, message = voice_check(findings[0].label, findings[1].label)
        return Overall(label=label, summary=message, disagreement=False)
    label, disagreement = fuse([finding.label for finding in findings])
    return Overall(
        label=label, summary=summarise(findings, disagreement), disagreement=disagreement
    )


def _result(
    analysis: Analysis,
    info: dict,
    status: AnalysisStatus,
    overall: Overall,
    output: mock_detectors.MockOutput,
) -> dict:
    codes = {code for finding in output.findings for code in finding.warnings}
    return AnalysisResult(
        analysis_id=analysis.id,
        created_at=analysis.created_at,
        modality=Modality(analysis.modality),
        status=status,
        overall=overall,
        findings=output.findings,
        # Metadata is not read until Stage 5, and the result says so.
        provenance=Provenance(
            c2pa="not_checked", exif_software=None, ai_tool_tags=[], watermark="not_checked"
        ),
        input=InputInfo(**info),
        warning_messages={code.value: WARNING_MESSAGES[code] for code in sorted(codes)},
    ).model_dump(mode="json")


def _attach_assets(
    session: Session,
    storage: Storage,
    analysis: Analysis,
    output: mock_detectors.MockOutput,
    stored: list[str],
) -> None:
    for asset in output.assets:
        key = analyses.storage_key(analysis.id, asset.kind, "png")
        storage.put_bytes(key, asset.data, "image/png")
        stored.append(key)
        session.add(
            File(
                analysis_id=analysis.id,
                kind=asset.kind,
                storage_key=key,
                mime="image/png",
                size_bytes=len(asset.data),
                delete_after=analysis.expires_at,
            )
        )
        url = analyses.asset_url(analysis.id, key)
        if asset.kind == FileKind.FRAME:
            asset.evidence.thumbnail_url = url  # type: ignore[union-attr]
        else:
            asset.evidence.url = url  # type: ignore[union-attr]


def run(session: Session, storage: Storage, analysis_id: str) -> None:
    """Take an analysis from queued to complete or failed.

    Does nothing if the analysis was deleted (cancelled) or already started.
    """
    analysis = session.get(Analysis, analysis_id)
    if analysis is None or analysis.status != AnalysisStatus.QUEUED:
        return
    job = session.scalars(select(Job).where(Job.analysis_id == analysis_id)).one()
    queued = analysis.result_json
    assert queued is not None  # set when the analysis was created
    info = dict(queued["input"])
    options = queued["options"]
    modality = analysis.modality
    analysis.status = AnalysisStatus.PROCESSING
    job.started_at = datetime.now(UTC)
    stored: list[str] = []
    try:
        for stage, progress in STAGES:
            job.stage, job.progress_pct = stage, progress
            session.commit()
            time.sleep(get_settings().mock_stage_delay_seconds)
            if session.get(Analysis, analysis_id, populate_existing=True) is None:
                return

        output = _detect(modality, info, options)
        locked = session.get(Analysis, analysis_id, with_for_update=True, populate_existing=True)
        if locked is None:
            return
        for file in analyses.files_of(session, analysis_id):
            url = analyses.asset_url(analysis_id, file.storage_key)
            if file.kind == FileKind.INPUT and modality != Modality.TEXT:
                info["media_url"] = url
            elif file.kind == FileKind.REFERENCE:
                info["reference_url"] = url
        _attach_assets(session, storage, locked, output, stored)
        overall = _decide(modality, output)
        locked.status = AnalysisStatus.COMPLETE
        locked.overall_label = overall.label
        locked.result_json = _result(locked, info, AnalysisStatus.COMPLETE, overall, output)
        locked.completed_at = job.finished_at = datetime.now(UTC)
        job.stage, job.progress_pct = "complete", 100
        session.commit()
    except Exception:
        # Log the id only: never file contents or text.
        logger.exception("Analysis %s failed", analysis_id)
        session.rollback()
        for key in stored:
            storage.delete(key)
        mark_failed(session, analysis_id)


def mark_failed(session: Session, analysis_id: str) -> None:
    analysis = session.get(Analysis, analysis_id)
    if analysis is None:
        return
    job = session.scalars(select(Job).where(Job.analysis_id == analysis_id)).one()
    overall = Overall(label=Label.FAILED, summary="The analysis failed.", disagreement=False)
    assert analysis.result_json is not None
    info = analysis.result_json["input"]
    analysis.status = AnalysisStatus.FAILED
    analysis.overall_label = Label.FAILED
    analysis.result_json = _result(
        analysis, info, AnalysisStatus.FAILED, overall, mock_detectors.MockOutput([])
    )
    job.stage, job.error_code = "failed", ErrorCode.INTERNAL_ERROR
    job.finished_at = datetime.now(UTC)
    session.commit()
