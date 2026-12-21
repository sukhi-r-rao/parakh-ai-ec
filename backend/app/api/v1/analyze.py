"""Upload endpoints (specification section 15)."""

import hashlib
import json
import tempfile
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, Request, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session
from starlette.datastructures import UploadFile as FormFile

from app.api.deps import identify
from app.config import get_settings
from app.db.models import Analysis, FileKind
from app.db.session import get_session
from app.limits import FileLimits, get_limits
from app.ratelimit import analyze_limit
from app.schemas.analyze import CreateResponse
from app.schemas.errors import AppError, ErrorCode, ErrorResponse
from app.schemas.result import AnalysisResult, AnalysisStatus, Modality
from app.services import analyses, queue, validation
from app.services.analyses import Upload
from app.services.storage import Storage, get_storage

router = APIRouter(
    dependencies=[Depends(identify)],
    prefix="/analyze",
    responses={status: {"model": ErrorResponse} for status in (400, 413, 415, 429, 503)},
)


def _too_large(limits: FileLimits) -> AppError:
    megabytes = limits.max_bytes // 1024**2
    return AppError(
        ErrorCode.FILE_TOO_LARGE,
        f"Files here must be {megabytes} MB or smaller.",
        {"max_bytes": limits.max_bytes},
    )


@contextmanager
def _receive(upload: UploadFile | FormFile, limits: FileLimits) -> Iterator[tuple[Path, str, str]]:
    """Copy an upload to a private temporary file: ``(path, display name, extension)``."""
    name = validation.display_name(upload.filename)
    extension = validation.extension_of(name, limits.extensions)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / f"upload.{extension}"
        size = 0
        with path.open("wb") as target:
            while chunk := upload.file.read(1024 * 1024):
                size += len(chunk)
                if size > limits.max_bytes:
                    raise _too_large(limits)
                target.write(chunk)
        if size == 0:
            raise AppError(ErrorCode.INVALID_INPUT, "The file is empty.")
        yield path, name, extension


def _wait_for_result(session: Session, analysis_id: str) -> AnalysisResult | None:
    deadline = time.monotonic() + get_settings().sync_wait_seconds
    while True:
        # End the transaction so the worker's commit becomes visible.
        session.rollback()
        analysis = session.get(Analysis, analysis_id, populate_existing=True)
        if analysis is not None and analysis.status == AnalysisStatus.COMPLETE:
            return AnalysisResult.model_validate(analysis.result_json)
        if analysis is None or analysis.status == AnalysisStatus.FAILED:
            return None
        if time.monotonic() >= deadline:
            return None
        time.sleep(0.2)


def _submit(
    session: Session,
    storage: Storage,
    response: Response,
    modality: Modality,
    queue_name: str,
    uploads: list[Upload],
    input_info: dict,
    options: dict,
) -> CreateResponse:
    analysis, job, token = analyses.create(session, storage, modality, uploads, input_info, options)
    analysis_id, job_id = analysis.id, job.id
    try:
        queue.dispatch(queue_name, analysis_id)
    except AppError:
        analyses.delete(session, storage, analysis_id, actor=None)
        raise
    result = _wait_for_result(session, analysis_id) if queue_name == "fast" else None
    response.status_code = 200 if result else 202
    return CreateResponse(analysis_id=analysis_id, job_id=job_id, access_token=token, result=result)


def _info(path: Path, name: str, **extra: object) -> dict:
    return {
        "filename_display": name,
        "size_bytes": path.stat().st_size,
        "sha256": analyses.sha256_of(path),
        **extra,
    }


ACCEPTED: dict[int | str, dict[str, Any]] = {
    202: {"model": CreateResponse, "description": "Queued. Poll the job."}
}


@router.post("/image", response_model=CreateResponse, responses=ACCEPTED)
@analyze_limit
def analyze_image(
    request: Request,
    response: Response,
    file: UploadFile = File(),
    session: Session = Depends(get_session),
    storage: Storage = Depends(get_storage),
) -> CreateResponse:
    queue.require_worker("fast")
    limits = get_limits().image
    with _receive(file, limits) as (path, name, extension):
        image = validation.check_image(path, extension, limits)
        return _submit(
            session,
            storage,
            response,
            Modality.IMAGE,
            "fast",
            [Upload(FileKind.INPUT, path, extension, image.mime)],
            _info(path, name),
            {"width": image.width, "height": image.height, "grayscale": image.grayscale},
        )


@router.post("/audio", response_model=CreateResponse, status_code=202)
@analyze_limit
def analyze_audio(
    request: Request,
    response: Response,
    file: UploadFile = File(),
    session: Session = Depends(get_session),
    storage: Storage = Depends(get_storage),
) -> CreateResponse:
    queue.require_worker("heavy")
    limits = get_limits().audio
    with _receive(file, limits) as (path, name, extension):
        media = validation.check_media(path, extension, limits)
        return _submit(
            session,
            storage,
            response,
            Modality.AUDIO,
            "heavy",
            [Upload(FileKind.INPUT, path, extension, media.mime)],
            _info(path, name, duration_s=media.duration_s),
            {},
        )


@router.post("/voice-check", response_model=CreateResponse, status_code=202)
@analyze_limit
def analyze_voice_check(
    request: Request,
    response: Response,
    reference: UploadFile = File(),
    suspicious: UploadFile = File(),
    session: Session = Depends(get_session),
    storage: Storage = Depends(get_storage),
) -> CreateResponse:
    queue.require_worker("heavy")
    reference_limits, limits = get_limits().reference, get_limits().audio
    with (
        _receive(reference, reference_limits) as (ref_path, _, ref_extension),
        _receive(suspicious, limits) as (path, name, extension),
    ):
        genuine = validation.check_media(ref_path, ref_extension, reference_limits)
        media = validation.check_media(path, extension, limits)
        return _submit(
            session,
            storage,
            response,
            Modality.VOICE_CHECK,
            "heavy",
            [
                Upload(FileKind.INPUT, path, extension, media.mime),
                Upload(FileKind.REFERENCE, ref_path, ref_extension, genuine.mime),
            ],
            _info(path, name, duration_s=media.duration_s),
            {"reference_sha256": analyses.sha256_of(ref_path)},
        )


@router.post("/video", response_model=CreateResponse, status_code=202)
@analyze_limit
def analyze_video(
    request: Request,
    response: Response,
    file: UploadFile = File(),
    session: Session = Depends(get_session),
    storage: Storage = Depends(get_storage),
) -> CreateResponse:
    queue.require_worker("heavy")
    limits = get_limits().video
    with _receive(file, limits) as (path, name, extension):
        media = validation.check_media(path, extension, limits, video=True)
        return _submit(
            session,
            storage,
            response,
            Modality.VIDEO,
            "heavy",
            [Upload(FileKind.INPUT, path, extension, media.mime)],
            _info(path, name, duration_s=media.duration_s),
            {"width": media.width, "height": media.height, "has_audio": media.has_audio},
        )


TEXT_BODY = {
    "requestBody": {
        "required": True,
        "content": {
            "application/json": {
                "schema": {
                    "type": "object",
                    "required": ["text"],
                    "properties": {"text": {"type": "string"}},
                }
            },
            "multipart/form-data": {
                "schema": {
                    "type": "object",
                    "required": ["file"],
                    "properties": {"file": {"type": "string", "format": "binary"}},
                }
            },
        },
    }
}


def _submit_text(
    session: Session, storage: Storage, response: Response, text: str, name: str
) -> CreateResponse:
    text = validation.check_words(text, get_limits().text)
    encoded = text.encode()
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "input.txt"
        path.write_bytes(encoded)
        info = {
            "filename_display": name,
            "size_bytes": len(encoded),
            "sha256": hashlib.sha256(encoded).hexdigest(),
        }
        upload = Upload(FileKind.INPUT, path, "txt", "text/plain")
        return _submit(session, storage, response, Modality.TEXT, "fast", [upload], info, {})


def _text_from_file(upload: FormFile) -> tuple[str, str]:
    limits = get_limits().text
    with _receive(upload, limits) as (path, name, extension):
        text, _ = validation.read_text_file(path, extension)
        return text, name


@router.post("/text", response_model=CreateResponse, responses=ACCEPTED, openapi_extra=TEXT_BODY)
@analyze_limit
async def analyze_text(
    request: Request,
    response: Response,
    session: Session = Depends(get_session),
    storage: Storage = Depends(get_storage),
) -> CreateResponse:
    await run_in_threadpool(queue.require_worker, "fast")
    limits = get_limits().text
    length = request.headers.get("content-length", "")
    # JSON escaping can make the body a few times longer than the text itself.
    if not length.isdigit() or int(length) > limits.max_bytes * 6:
        raise _too_large(limits)

    if request.headers.get("content-type", "").startswith("multipart/"):
        async with request.form(max_files=1, max_fields=1) as form:
            upload = form.get("file")
            if not isinstance(upload, FormFile):
                raise AppError(ErrorCode.INVALID_INPUT, "Attach a file in the field 'file'.")
            text, name = await run_in_threadpool(_text_from_file, upload)
    else:
        try:
            text = json.loads(await request.body())["text"]
            assert isinstance(text, str)
            text.encode()  # rejects unpaired surrogates
        except (ValueError, KeyError, TypeError, AssertionError) as error:
            raise AppError(ErrorCode.INVALID_INPUT, 'Send {"text": "..."} or a file.') from error
        if len(text.encode()) > limits.max_bytes:
            raise _too_large(limits)
        name = "Pasted text"
    return await run_in_threadpool(_submit_text, session, storage, response, text, name)
