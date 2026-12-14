"""Stand-in detectors for Stage 2. NOTHING here analyses content.

The outcome is picked from the file's SHA-256, so the same file always gives the
same answer and all outcomes can be reached. Every result carries the
``mock_result`` warning and a ``mock_*`` model name. Stages 4 to 7 replace this
module with real detectors.
"""

import io
import math
from dataclasses import dataclass, field

from PIL import Image, ImageDraw

from app.schemas.result import (
    DetectorResult,
    Evidence,
    FrameEvidence,
    HeatmapEvidence,
    SegmentEvidence,
    SpectrogramEvidence,
)
from app.schemas.warnings import WarningCode
from ml.common.decision.labels import Label

OUTCOMES = (Label.INDICATORS_DETECTED, Label.NO_STRONG_INDICATORS, Label.INCONCLUSIVE)
SPEAKER_OUTCOMES = (Label.SAME_SPEAKER, Label.DIFFERENT_SPEAKER, Label.INCONCLUSIVE)

_PROBABILITY = {
    Label.INDICATORS_DETECTED: 0.91,
    Label.NO_STRONG_INDICATORS: 0.07,
    Label.INCONCLUSIVE: 0.52,
    Label.SAME_SPEAKER: 0.93,
    Label.DIFFERENT_SPEAKER: 0.08,
}
# detector -> (negative class, positive class)
_CLASSES = {
    "audio_spoof": ("bonafide", "spoof"),
    "image": ("real", "generated"),
    "video_face": ("real", "manipulated"),
    "text": ("human", "ai"),
    "speaker_match": ("different", "same"),
}


@dataclass
class Asset:
    """A generated picture. ``evidence`` receives its URL once it is stored."""

    kind: str
    data: bytes
    evidence: HeatmapEvidence | SpectrogramEvidence | FrameEvidence


@dataclass
class MockOutput:
    findings: list[DetectorResult]
    assets: list[Asset] = field(default_factory=list)


def outcome(digest: str, position: int = 0) -> Label:
    """Deterministic pick. ``position`` gives independent picks from one file."""
    return OUTCOMES[(int(digest[:12], 16) // 3**position) % 3]


def _finding(
    detector: str,
    task: str,
    label: Label,
    evidence: list[Evidence] | None = None,
    warnings: list[WarningCode] | None = None,
) -> DetectorResult:
    negative, positive = _CLASSES[detector]
    probability = _PROBABILITY[label]
    if label == Label.INCONCLUSIVE:
        prediction_set = [negative, positive]
    elif label in (Label.INDICATORS_DETECTED, Label.SAME_SPEAKER):
        prediction_set = [positive]
    else:
        prediction_set = [negative]
    return DetectorResult(
        detector=detector,
        task=task,
        label=label,
        raw_score=round(math.log(probability / (1 - probability)), 2),
        calibrated_probability=probability,
        prediction_set=prediction_set,
        alpha=0.05,
        ood_flag=False,
        evidence=evidence or [],
        warnings=[WarningCode.MOCK_RESULT, *(warnings or [])],
        model_name=f"mock_{detector}",
        model_version="0.0.0",
    )


def _png(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _score(label: Label, index: int) -> float:
    """A slightly varying per-part score around the file's probability."""
    return round(min(0.99, max(0.01, _PROBABILITY[label] + 0.05 * math.sin(index * 1.7))), 2)


def image(digest: str, width: int, height: int, warnings: list[WarningCode]) -> MockOutput:
    scale = 512 / max(width, height)
    size = (max(1, round(width * scale)), max(1, round(height * scale)))
    heatmap = Image.new("RGBA", size, (220, 60, 20, 0))
    heatmap.putalpha(Image.radial_gradient("L").point(lambda value: 255 - value).resize(size))
    evidence = HeatmapEvidence(url="")
    finding = _finding("image", "ai_generation_indicator", outcome(digest), [evidence], warnings)
    return MockOutput([finding], [Asset("heatmap", _png(heatmap), evidence)])


def _segments(label: Label, duration: float) -> list[SegmentEvidence]:
    """4-second windows with 2-second overlap, as section 8.1 specifies."""
    starts = [float(s) for s in range(0, max(1, math.ceil(duration - 2)), 2)]
    return [
        SegmentEvidence(
            start_s=start, end_s=round(min(start + 4, duration), 2), score=_score(label, index)
        )
        for index, start in enumerate(starts)
    ]


def audio(digest: str, duration: float, position: int = 0) -> MockOutput:
    label = outcome(digest, position)
    picture = Image.new("RGB", (640, 160), (24, 30, 42))
    draw = ImageDraw.Draw(picture)
    for x in range(0, 640, 4):
        level = int(70 + 60 * math.sin(x / 23) * math.cos(x / 61))
        draw.rectangle([x, 160 - level, x + 2, 160], fill=(232, 185, 49))
    draw.text((8, 8), "MOCK SPECTROGRAM - not computed from your audio", fill=(255, 255, 255))
    spectrogram = SpectrogramEvidence(url="")
    finding = _finding(
        "audio_spoof",
        "ai_generation_indicator",
        label,
        [*_segments(label, duration), spectrogram],
        [WarningCode.VERY_SHORT] if duration < 3 else [],
    )
    return MockOutput([finding], [Asset("spectrogram", _png(picture), spectrogram)])


def voice_check(digest: str, reference_digest: str, duration: float) -> MockOutput:
    speaker = SPEAKER_OUTCOMES[int(reference_digest[:8], 16) % 3]
    spoof = audio(digest, duration)
    match = _finding("speaker_match", "speaker_verification", speaker)
    return MockOutput([match, *spoof.findings], spoof.assets)


def video(digest: str, duration: float, width: int, height: int, has_audio: bool) -> MockOutput:
    label = outcome(digest)
    side = min(width, height) // 3
    left, top = (width - side) // 2, (height - side) // 3
    frames = [
        FrameEvidence(
            timestamp_s=index * 0.5,
            score=_score(label, index),
            face_box=(left, top, left + side, top + side),
        )
        for index in range(min(240, int(duration / 0.5)))
    ]
    finding = _finding(
        "video_face",
        "manipulation_indicator",
        label,
        list(frames),
        [] if has_audio else [WarningCode.NO_AUDIO_TRACK],
    )
    assets = []
    # Pydantic copies the list, not the frame objects, so URLs set later reach the finding.
    for frame in sorted(frames, key=lambda f: f.score, reverse=True)[:6]:
        picture = Image.new("RGB", (240, 135), (71, 85, 105))
        draw = ImageDraw.Draw(picture)
        draw.rectangle([90, 30, 150, 100], outline=(232, 185, 49), width=3)
        draw.text((8, 8), f"MOCK FRAME {frame.timestamp_s:.1f}s", fill=(255, 255, 255))
        assets.append(Asset("frame", _png(picture), frame))
    output = MockOutput([finding], assets)
    if has_audio:
        track = audio(digest, duration, position=1)
        output.findings += track.findings
        output.assets += track.assets
    return output


def text(digest: str) -> MockOutput:
    return MockOutput([_finding("text", "ai_generation_indicator", outcome(digest))])
