"""Builds small synthetic files for tests. Nothing here is a real recording or photo."""

import io
import shutil
import subprocess
from pathlib import Path

from PIL import Image


def has_decoders() -> bool:
    """True when FFmpeg and libmagic are available (the test container and CI)."""
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        return False
    try:
        import magic

        magic.from_buffer(b"text", mime=True)
    except Exception:
        return False
    return True


def ffmpeg(*args: str) -> None:
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", *args], check=True)


def image(path: Path, size: tuple[int, int] = (96, 80), mode: str = "RGB") -> Path:
    colour = {"RGB": (30, 90, 160), "RGBA": (30, 90, 160, 120), "L": 128, "CMYK": (0, 60, 80, 0)}
    Image.new(mode, size, colour[mode]).save(path)
    return path


_AUDIO_CODECS = {
    "wav": ["-c:a", "pcm_s16le"],
    "mp3": ["-c:a", "libmp3lame"],
    "m4a": ["-c:a", "aac"],
    "ogg": ["-c:a", "libvorbis"],
    "opus": ["-c:a", "libopus", "-b:a", "24k"],
}


def audio(path: Path, seconds: float = 3, rate: int = 16000, channels: int = 1) -> Path:
    ffmpeg(
        "-f",
        "lavfi",
        "-i",
        f"sine=frequency=330:sample_rate={rate}:duration={seconds}",
        "-ac",
        str(channels),
        *_AUDIO_CODECS[path.suffix[1:]],
        str(path),
    )
    return path


def video(
    path: Path,
    seconds: float = 3,
    size: str = "320x240",
    with_audio: bool = True,
    rate: str = "10",
) -> Path:
    args = ["-f", "lavfi", "-i", f"testsrc=size={size}:rate={rate}:duration={seconds}"]
    if with_audio:
        args += ["-f", "lavfi", "-i", f"sine=duration={seconds}", "-shortest"]
    codecs = (
        ["-c:v", "libvpx", "-c:a", "libopus"]
        if path.suffix == ".webm"
        else ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac"]
    )
    ffmpeg(*args, *codecs, str(path))
    return path


def words(count: int) -> str:
    return " ".join(["message"] * count)


def docx_file(path: Path, text: str) -> Path:
    import docx

    document = docx.Document()
    document.add_paragraph(text)
    document.save(str(path))
    return path


def pdf_file(path: Path, text: str) -> Path:
    """A one-page PDF with the words wrapped over several lines."""
    tokens = text.split()
    lines = [" ".join(tokens[i : i + 8]) for i in range(0, len(tokens), 8)]
    body = "BT /F1 10 Tf 14 TL 40 780 Td " + " ".join(f"({line}) Tj T*" for line in lines) + " ET"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
        "/Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(body)} >>\nstream\n{body}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for number, content in enumerate(objects, start=1):
        offsets.append(out.tell())
        out.write(f"{number} 0 obj\n{content}\nendobj\n".encode())
    start = out.tell()
    out.write(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode())
    for offset in offsets:
        out.write(f"{offset:010d} 00000 n \n".encode())
    out.write(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode()
    )
    path.write_bytes(out.getvalue())
    return path
