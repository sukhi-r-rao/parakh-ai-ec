"""Image, video and text findings, with stand-ins for the models."""

import io
import shutil
import subprocess
from pathlib import Path

import pytest
from PIL import Image

from app.schemas.warnings import WarningCode
from app.services import media_detectors
from ml.common.decision.labels import Label


def png() -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (120, 80), (10, 20, 30)).save(out, "PNG")
    return out.getvalue()


def constant(value: float):  # type: ignore[no-untyped-def]
    return lambda model, pictures: [value] * len(pictures)


def test_image_finding_and_heatmap() -> None:
    output = media_detectors.image(png(), [], score=constant(0.9))
    result = output.findings[0]
    assert result.label == Label.INDICATORS_DETECTED
    assert WarningCode.BORROWED_MODEL in result.warnings
    assert WarningCode.MOCK_RESULT not in result.warnings
    output.assets[0].evidence.url = "/h.png"  # type: ignore[union-attr]
    assert result.evidence[0].url == "/h.png"  # type: ignore[union-attr]


def test_text_in_the_middle_is_inconclusive() -> None:
    output = media_detectors.text("some words", score=lambda _: 0.5)
    assert output.findings[0].label == Label.INCONCLUSIVE


@pytest.fixture
def clip(tmp_path: Path) -> bytes:
    if not shutil.which("ffmpeg"):
        pytest.skip("needs ffmpeg")
    path = tmp_path / "v.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=duration=4:size=320x240:rate=10",
         "-pix_fmt", "yuv420p", str(path)],
        check=True,
    )  # fmt: skip
    return path.read_bytes()


def test_video_with_faces(clip: bytes) -> None:
    output = media_detectors.video(
        clip, 4.0, score=constant(0.1), find_face=lambda _: (10, 10, 100, 100)
    )
    assert [f.detector for f in output.findings] == ["video_face", "video_frames"]
    assert all(f.label == Label.NO_STRONG_INDICATORS for f in output.findings)
    assert output.assets
    output.assets[0].evidence.thumbnail_url = "/f.png"  # type: ignore[union-attr]
    assert any(e.thumbnail_url == "/f.png" for e in output.findings[0].evidence)  # type: ignore[union-attr]


def test_video_without_a_face_says_so(clip: bytes) -> None:
    output = media_detectors.video(clip, 4.0, score=constant(0.9), find_face=lambda _: None)
    assert output.findings[0].label == Label.INCONCLUSIVE
    assert WarningCode.NO_FACE in output.findings[0].warnings
