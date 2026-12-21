"""Image, video-frame and text findings from the ready-made models."""

import io
import subprocess
import tempfile
from collections.abc import Callable
from pathlib import Path

from PIL import Image, ImageOps

from app.config import get_settings
from app.schemas.result import DetectorResult, Evidence, FrameEvidence, HeatmapEvidence
from app.schemas.warnings import WarningCode
from app.services.findings import finding
from app.services.mock_detectors import Asset, MockOutput
from ml.common import borrowed
from ml.common.decision.labels import Label

Box = tuple[int, int, int, int]
ImageScorer = Callable[[borrowed.Borrowed, list[Image.Image]], list[float]]
MAX_FRAMES, THUMBNAILS, GRID = 16, 6, 5
WARNINGS = [WarningCode.BORROWED_MODEL, WarningCode.UNCALIBRATED]


def enabled(model: borrowed.Borrowed) -> bool:
    root = get_settings().models_dir
    return bool(root) and (Path(root) / model.folder / "model.safetensors").is_file()


def _score_images(model: borrowed.Borrowed, pictures: list[Image.Image]) -> list[float]:
    from ml.common import classify  # PyTorch is only in the model workers' image

    return classify.images(Path(get_settings().models_dir), model, pictures)


def _score_text(content: str) -> float:
    from ml.common import classify

    return classify.text(Path(get_settings().models_dir), borrowed.TEXT, content)


def _finding(
    detector: str,
    model: borrowed.Borrowed,
    probability: float,
    evidence: list[Evidence],
    warnings: list[WarningCode],
    classes: tuple[str, str],
    task: str = "ai_generation_indicator",
    label: Label | None = None,
) -> DetectorResult:
    result = finding(
        detector, task, probability, warnings, model.repo, model.revision[:12],
        classes=classes, label=label,
    )  # fmt: skip
    result.evidence = evidence
    return result


def _png(picture: Image.Image) -> bytes:
    out = io.BytesIO()
    picture.save(out, "PNG")
    return out.getvalue()


def _heatmap(picture: Image.Image, base: float, score: ImageScorer) -> Image.Image:
    """Grey out one cell at a time: the cells whose loss lowers the score mattered most."""
    width, height = picture.size
    boxes = [
        (c * width // GRID, r * height // GRID, (c + 1) * width // GRID, (r + 1) * height // GRID)
        for r in range(GRID)
        for c in range(GRID)
    ]
    covered = []
    for box in boxes:
        copy = picture.copy()
        copy.paste((128, 128, 128), box)
        covered.append(copy)
    drops = [max(0.0, base - value) for value in score(borrowed.IMAGE, covered)]
    top = max(drops) or 1.0
    alpha = Image.new("L", (GRID, GRID))
    alpha.putdata([int(200 * drop / top) if max(drops) > 0.02 else 0 for drop in drops])
    overlay = Image.new("RGBA", picture.size, (220, 60, 20, 0))
    overlay.putalpha(alpha.resize(picture.size, Image.Resampling.BICUBIC))
    return overlay


def image(
    data: bytes, warnings: list[WarningCode], score: ImageScorer = _score_images
) -> MockOutput:
    with Image.open(io.BytesIO(data)) as opened:
        picture = ImageOps.exif_transpose(opened).convert("RGB")
    picture.thumbnail((1024, 1024))
    probability = score(borrowed.IMAGE, [picture])[0]
    evidence = HeatmapEvidence(url="")
    result = _finding(
        "image", borrowed.IMAGE, probability, [evidence], [*WARNINGS, *warnings],
        ("real", "generated"),
    )  # fmt: skip
    heatmap = _png(_heatmap(picture, probability, score))
    return MockOutput([result], [Asset("heatmap", heatmap, result.evidence[0])])  # type: ignore[arg-type]


def _frames(data: bytes, duration: float) -> list[tuple[float, Image.Image]]:
    """Up to MAX_FRAMES pictures spread evenly over the video."""
    step = max(duration / MAX_FRAMES, 0.5)
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder) / "input"
        source.write_bytes(data)
        subprocess.run(
            ["ffmpeg", "-nostdin", "-v", "error", "-protocol_whitelist", "file,pipe",
             "-i", str(source), "-an",
             "-vf", f"fps=1/{step},scale='min(960,iw)':-2", "-frames:v", str(MAX_FRAMES),
             str(Path(folder) / "f%03d.png")],
            check=True, timeout=300, capture_output=True,
        )  # fmt: skip
        frames = []
        for index, path in enumerate(sorted(Path(folder).glob("f*.png"))):
            with Image.open(path) as opened:
                frames.append((round(index * step, 2), opened.convert("RGB")))
    return frames


def _largest_face(picture: Image.Image) -> Box | None:
    import cv2
    import numpy as np

    cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    grey = cv2.cvtColor(np.asarray(picture), cv2.COLOR_RGB2GRAY)
    faces = cascade.detectMultiScale(grey, scaleFactor=1.1, minNeighbors=6, minSize=(60, 60))
    if len(faces) == 0:
        return None
    x, y, w, h = (int(v) for v in max(faces, key=lambda f: f[2] * f[3]))
    return x, y, x + w, y + h


def _crop(picture: Image.Image, box: Box) -> Image.Image:
    left, top, right, bottom = box
    margin = (right - left) // 5
    return picture.crop(
        (max(0, left - margin), max(0, top - margin),
         min(picture.width, right + margin), min(picture.height, bottom + margin))
    )  # fmt: skip


def _top_mean(scores: list[float]) -> float:
    top = sorted(scores, reverse=True)[: max(1, round(len(scores) * 0.3))]
    return sum(top) / len(top)


def video(
    data: bytes,
    duration: float,
    score: ImageScorer = _score_images,
    find_face: Callable[[Image.Image], Box | None] = _largest_face,
) -> MockOutput:
    """Two checks on the pictures: faces for manipulation, whole frames for generation."""
    frames = _frames(data, duration)
    if not frames:
        raise ValueError("no frames could be read from the video")
    faces = [(t, picture, box) for t, picture in frames if (box := find_face(picture))]

    results, assets = [], []
    if faces:
        scores = score(borrowed.FACE, [_crop(p, box) for _, p, box in faces])
        evidence = [
            FrameEvidence(timestamp_s=t, score=round(s, 4), face_box=box)
            for (t, _, box), s in zip(faces, scores, strict=True)
        ]
        result = _finding(
            "video_face", borrowed.FACE, _top_mean(scores), list(evidence), list(WARNINGS),
            ("real", "manipulated"), task="manipulation_indicator",
        )  # fmt: skip
        ranked = sorted(zip(result.evidence, faces, strict=True), key=lambda x: -x[0].score)  # type: ignore[union-attr]
        for item, (_, picture, _box) in ranked[:THUMBNAILS]:
            small = picture.copy()
            small.thumbnail((320, 320))
            assets.append(Asset("frame", _png(small), item))  # type: ignore[arg-type]
    else:
        result = _finding(
            "video_face", borrowed.FACE, 0.5, [], [*WARNINGS, WarningCode.NO_FACE],
            ("real", "manipulated"), task="manipulation_indicator", label=Label.INCONCLUSIVE,
        )  # fmt: skip
    results.append(result)

    whole = score(borrowed.IMAGE, [picture for _, picture in frames])
    results.append(
        _finding(
            "video_frames", borrowed.IMAGE, sum(whole) / len(whole), [], list(WARNINGS),
            ("real", "generated"),
        )  # fmt: skip
    )
    return MockOutput(results, assets)


def text(content: str, score: Callable[[str], float] = _score_text) -> MockOutput:
    return MockOutput(
        [_finding("text", borrowed.TEXT, score(content), [], list(WARNINGS), ("human", "ai"))]
    )
