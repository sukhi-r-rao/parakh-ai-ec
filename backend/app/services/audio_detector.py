"""The real audio finding: preprocessing, window scores, clip score and spectrogram."""

import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np

from app.config import get_settings
from app.schemas.result import (
    DetectorResult,
    SegmentEvidence,
    SpectrogramEvidence,
)
from app.schemas.warnings import WarningCode
from app.services.findings import finding, logit
from app.services.mock_detectors import Asset, MockOutput
from ml.audio.preprocess import AudioRejected, decode, prepare
from ml.audio.scoring import clip_score
from ml.audio.spectrogram import spectrogram_png
from ml.common.decision.labels import Label

MODEL_NAME, MODEL_VERSION = "ssl_aasist_asvspoof2019", "0.1.0"


def enabled() -> bool:
    return Path(get_settings().audio_model_path or "-missing-").is_file()


@lru_cache
def _scorer(path: str):  # type: ignore[no-untyped-def]
    from ml.audio.infer import load_scorer  # PyTorch is only in the model worker's image

    return load_scorer(Path(path))


def calibrate(score: float, calibration: dict[str, float] | None) -> float:
    """Platt scaling, fitted on validation scores. Without it the score passes through."""
    if not calibration:
        return score
    return 1 / (1 + math.exp(-(calibration["a"] * logit(score) + calibration["b"])))


def _calibration() -> dict[str, float] | None:
    model = get_settings().audio_model_path
    if not model:
        return None
    path = Path(model).with_name("calibration.json")
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def _finding(
    probability: float, warnings: list[WarningCode], raw: float, label: Label | None = None
) -> DetectorResult:
    return finding(
        "audio_spoof", "ai_generation_indicator", probability, warnings, MODEL_NAME,
        MODEL_VERSION, classes=("bonafide", "spoof"), raw=raw, label=label,
    )  # fmt: skip


def analyse(data: bytes, score=None) -> MockOutput:  # type: ignore[no-untyped-def]
    """Analyse one file. `score` is for tests; by default the configured model is used."""
    try:
        prepared = prepare(decode(data))
    except AudioRejected:
        warnings = [WarningCode.UNUSABLE_AUDIO]
        return MockOutput([_finding(0.5, warnings, 0.5, Label.INCONCLUSIVE)])

    score = score or _scorer(get_settings().audio_model_path)
    scores = score(np.stack([w.samples for w in prepared.windows]))
    raw = clip_score(scores)
    calibration = _calibration()
    probability = calibrate(raw, calibration)
    warnings = [WarningCode(code) for code in prepared.warnings]
    warnings.append(WarningCode.LIMITED_TRAINING)
    if not calibration:
        warnings.append(WarningCode.UNCALIBRATED)
    result = _finding(probability, warnings, raw)
    offset = prepared.offset_s
    spectrogram = SpectrogramEvidence(url="")
    result.evidence = [
        *[
            SegmentEvidence(
                start_s=round(offset + w.start_s, 2),
                end_s=round(offset + w.end_s, 2),
                score=round(calibrate(s, calibration), 4),
            )
            for w, s in zip(prepared.windows, scores, strict=True)
        ],
        spectrogram,
    ]
    # Pydantic keeps the same object, so the URL set when the picture is stored reaches it.
    spectrogram = result.evidence[-1]  # type: ignore[assignment]
    asset = Asset("spectrogram", spectrogram_png(prepared.audio), spectrogram)
    return MockOutput([result], [asset])
