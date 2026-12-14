"""Checks every upload must pass (specification sections 3 and 19).

The extension, the MIME type sniffed from the bytes and a full decode must all
agree. Uploaded files are untrusted: decoders get CPU and memory limits, and
FFmpeg may only open local files with the demuxer matching the extension.
"""

import io
import json
import shutil
import subprocess
import unicodedata
import zipfile
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from app.limits import AudioLimits, ImageLimits, TextLimits, VideoLimits
from app.schemas.errors import AppError, ErrorCode

MAX_DISPLAY_NAME = 100
DECODE_CPU_SECONDS = 120
DECODE_MEMORY_BYTES = 4 * 1024**3
MAX_PDF_PAGES = 100
MAX_DOCX_UNPACKED_BYTES = 25 * 1024**2

# Image.open refuses decompression bombs above this many pixels.
Image.MAX_IMAGE_PIXELS = 64_000_000

DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

# extension -> (accepted sniffed MIME types, FFmpeg demuxer or Pillow format)
IMAGE_TYPES = {
    "jpg": ({"image/jpeg"}, "JPEG"),
    "jpeg": ({"image/jpeg"}, "JPEG"),
    "png": ({"image/png"}, "PNG"),
    "webp": ({"image/webp"}, "WEBP"),
}
AUDIO_TYPES = {
    "wav": ({"audio/x-wav", "audio/wav"}, "wav"),
    "mp3": ({"audio/mpeg"}, "mp3"),
    "m4a": ({"audio/x-m4a", "audio/mp4", "video/mp4"}, "mov"),
    "ogg": ({"audio/ogg", "application/ogg"}, "ogg"),
    "opus": ({"audio/ogg", "audio/opus", "application/ogg"}, "ogg"),
}
VIDEO_TYPES = {
    "mp4": ({"video/mp4"}, "mov"),
    "mov": ({"video/quicktime", "video/mp4"}, "mov"),
    "webm": ({"video/webm", "video/x-matroska"}, "matroska"),
}
TEXT_TYPES = {
    "txt": {"text/plain"},
    "pdf": {"application/pdf"},
    "docx": {DOCX_MIME, "application/zip"},
}


@dataclass(frozen=True)
class MediaInfo:
    mime: str
    duration_s: float
    has_audio: bool
    width: int | None = None
    height: int | None = None


@dataclass(frozen=True)
class ImageInfo:
    mime: str
    width: int
    height: int
    grayscale: bool


def display_name(filename: str | None) -> str:
    """Return a safe name for display. It is never used in a storage path."""
    name = unicodedata.normalize("NFC", filename or "")
    if not name:
        raise AppError(ErrorCode.INVALID_INPUT, "The file has no name.")
    if "/" in name or "\\" in name or any(unicodedata.category(c) == "Cc" for c in name):
        raise AppError(ErrorCode.INVALID_INPUT, "The file name contains characters not allowed.")
    if len(name) <= MAX_DISPLAY_NAME:
        return name
    suffix = Path(name).suffix[:10]
    return name[: MAX_DISPLAY_NAME - len(suffix)] + suffix


def extension_of(name: str, allowed: list[str]) -> str:
    extension = Path(name).suffix.lower().lstrip(".")
    if extension not in allowed:
        listed = ", ".join(f".{item}" for item in allowed)
        raise AppError(
            ErrorCode.UNSUPPORTED_FORMAT,
            f"This file type is not supported here. Allowed: {listed}.",
            {"allowed": allowed},
        )
    return extension


def sniff_mime(path: Path) -> str:
    """Identify the file from its bytes."""
    import magic  # needs the libmagic system library

    return str(magic.from_file(str(path), mime=True))


def _check_mime(path: Path, extension: str, accepted: set[str]) -> str:
    mime = sniff_mime(path)
    if mime not in accepted:
        raise AppError(
            ErrorCode.MIME_MISMATCH,
            f"The file's contents do not match its .{extension} name.",
        )
    return mime


def _corrupt(kind: str) -> AppError:
    return AppError(ErrorCode.CORRUPT_FILE, f"The {kind} file is damaged and cannot be read.")


def check_image(path: Path, extension: str, limits: ImageLimits) -> ImageInfo:
    accepted, expected_format = IMAGE_TYPES[extension]
    mime = _check_mime(path, extension, accepted)
    size_error = AppError(
        ErrorCode.INVALID_INPUT,
        f"Images must be between {limits.min_side} and {limits.max_side} pixels on each side.",
        {"min_side": limits.min_side, "max_side": limits.max_side},
    )
    try:
        with Image.open(path) as image:
            if image.format != expected_format:
                raise AppError(ErrorCode.MIME_MISMATCH, "The image does not match its name.")
            # The size comes from the header, so check it before decoding any pixels.
            width, height = image.size
            if min(width, height) < limits.min_side or max(width, height) > limits.max_side:
                raise size_error
            image.load()
            grayscale = image.mode in {"1", "L", "LA", "I", "I;16"}
    except Image.DecompressionBombError as error:
        raise size_error from error
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as error:
        raise _corrupt("image") from error
    return ImageInfo(mime=mime, width=width, height=height, grayscale=grayscale)


def _run_decoder(command: list[str]) -> subprocess.CompletedProcess[str]:
    if shutil.which("prlimit"):
        command = [
            "prlimit",
            f"--cpu={DECODE_CPU_SECONDS}",
            f"--as={DECODE_MEMORY_BYTES}",
            *command,
        ]
    try:
        return subprocess.run(
            command,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=DECODE_CPU_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise _corrupt("media") from error


def _wav_is_truncated(path: Path) -> bool:
    """FFmpeg decodes a cut-off WAV without complaint, so compare the header size."""
    with path.open("rb") as handle:
        header = handle.read(8)
    declared = int.from_bytes(header[4:8], "little")
    # 0 and 0xFFFFFFFF mean "unknown length", written by streaming recorders.
    return declared not in (0, 0xFFFFFFFF) and declared + 8 > path.stat().st_size


def _duration_error(limits: AudioLimits) -> AppError:
    return AppError(
        ErrorCode.DURATION_OUT_OF_RANGE,
        f"The clip must be {limits.min_seconds:g} to {limits.max_seconds:g} seconds long.",
        {"min_seconds": limits.min_seconds, "max_seconds": limits.max_seconds},
    )


def check_media(
    path: Path, extension: str, limits: AudioLimits, *, video: bool = False
) -> MediaInfo:
    """Validate an audio or video file by probing and then decoding all of it."""
    accepted, demuxer = (VIDEO_TYPES if video else AUDIO_TYPES)[extension]
    mime = _check_mime(path, extension, accepted)
    kind = "video" if video else "audio"
    source = ["-protocol_whitelist", "file,pipe", "-f", demuxer]

    if demuxer == "wav" and _wav_is_truncated(path):
        raise _corrupt(kind)

    probe = _run_decoder(
        ["ffprobe", "-v", "error", *source, "-show_streams", "-show_format", "-of", "json"]
        + [str(path)]
    )
    if probe.returncode != 0:
        raise _corrupt(kind)
    info = json.loads(probe.stdout)
    streams = info.get("streams", [])
    audio = [s for s in streams if s.get("codec_type") == "audio"]
    pictures = [
        s
        for s in streams
        if s.get("codec_type") == "video" and not s.get("disposition", {}).get("attached_pic")
    ]
    if (video and not pictures) or (not video and not audio):
        raise AppError(ErrorCode.INVALID_INPUT, f"No {kind} was found in this file.")

    declared = float(info.get("format", {}).get("duration") or 0)
    if declared > limits.max_seconds + 0.5:
        raise _duration_error(limits)

    width = height = None
    if video:
        assert isinstance(limits, VideoLimits)
        width, height = int(pictures[0]["width"]), int(pictures[0]["height"])
        # Comparing long and short sides accepts upright phone videos.
        long_side, short_side = max(width, height), min(width, height)
        if long_side > limits.max_long_side or short_side > limits.max_short_side:
            raise AppError(
                ErrorCode.INVALID_INPUT,
                f"Videos must be at most {limits.max_long_side} x {limits.max_short_side}.",
            )

    streams_to_decode = ["-map", "0:v:0", "-map", "0:a?"] if video else ["-map", "0:a:0"]
    decode = _run_decoder(
        ["ffmpeg", "-nostdin", "-v", "warning", "-xerror", *source, "-i", str(path)]
        + streams_to_decode
        + ["-t", str(limits.max_seconds + 1), "-progress", "pipe:1", "-f", "null", "-"]
    )
    # A cut-off WebM or MKV only produces a warning, and FFmpeg still exits 0.
    if decode.returncode != 0 or "File ended prematurely" in decode.stderr:
        raise _corrupt(kind)
    times = [
        line.split("=", 1)[1]
        for line in decode.stdout.splitlines()
        if line.startswith("out_time_us=")
    ]
    if not times or not times[-1].isdigit():
        raise _corrupt(kind)
    duration = int(times[-1]) / 1_000_000
    if not limits.min_seconds <= duration <= limits.max_seconds + 0.5:
        raise _duration_error(limits)
    return MediaInfo(
        mime=mime,
        duration_s=round(duration, 2),
        has_audio=bool(audio),
        width=width,
        height=height,
    )


def _docx_text(data: bytes) -> str:
    import docx

    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if sum(item.file_size for item in archive.infolist()) > MAX_DOCX_UNPACKED_BYTES:
            raise _corrupt("document")
    return "\n".join(paragraph.text for paragraph in docx.Document(io.BytesIO(data)).paragraphs)


def _pdf_text(data: bytes) -> str:
    import pdfplumber

    with pdfplumber.open(io.BytesIO(data)) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages[:MAX_PDF_PAGES])


def read_text_file(path: Path, extension: str) -> tuple[str, str]:
    """Return ``(extracted text, mime)`` from a .txt, .pdf or .docx file."""
    mime = _check_mime(path, extension, TEXT_TYPES[extension])
    data = path.read_bytes()
    try:
        if extension == "txt":
            return data.decode("utf-8-sig"), mime
        return (_pdf_text(data) if extension == "pdf" else _docx_text(data)), mime
    except AppError:
        raise
    except Exception as error:  # the parsers raise many unrelated types
        raise _corrupt("document") from error


def check_words(text: str, limits: TextLimits) -> str:
    """Normalise the text and enforce the word limits."""
    normalised = " ".join(unicodedata.normalize("NFC", text).split())
    words = len(normalised.split())
    if words < limits.min_words:
        raise AppError(
            ErrorCode.TEXT_TOO_SHORT,
            f"Enter at least {limits.min_words} words.",
            {"min_words": limits.min_words, "words": words},
        )
    if words > limits.max_words:
        raise AppError(
            ErrorCode.INVALID_INPUT,
            f"Text must be {limits.max_words:,} words or fewer.",
            {"max_words": limits.max_words, "words": words},
        )
    return normalised
