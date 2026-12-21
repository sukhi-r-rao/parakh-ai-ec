"""The real audio finding, with a stand-in for the model."""

import io
import wave

import numpy as np
import pytest

from app.schemas.result import SegmentEvidence
from app.schemas.warnings import WarningCode
from app.services import audio_detector
from ml.common.decision.labels import Label

RATE = 16000


def wav(seconds: float, lead_silence: float = 0.0) -> bytes:
    t = np.arange(int(seconds * RATE)) / RATE
    audio = np.concatenate([np.zeros(int(lead_silence * RATE)), 0.4 * np.sin(2 * np.pi * 220 * t)])
    out = io.BytesIO()
    with wave.open(out, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(RATE)
        handle.writeframes((audio * 32767).astype("<i2").tobytes())
    return out.getvalue()


@pytest.mark.parametrize(
    ("value", "label"),
    [
        (0.95, Label.INDICATORS_DETECTED),
        (0.05, Label.NO_STRONG_INDICATORS),
        (0.5, Label.INCONCLUSIVE),
    ],
)
def test_the_score_decides_the_label(value: float, label: Label) -> None:
    output = audio_detector.analyse(wav(9), score=lambda w: [value] * len(w))
    finding = output.findings[0]
    assert finding.label == label
    assert finding.calibrated_probability == value
    assert WarningCode.MOCK_RESULT not in finding.warnings
    assert WarningCode.UNCALIBRATED in finding.warnings
    assert output.assets[0].data.startswith(b"\x89PNG")


def test_segment_times_refer_to_the_original_file() -> None:
    output = audio_detector.analyse(wav(6, lead_silence=2), score=lambda w: [0.9] * len(w))
    segments = [e for e in output.findings[0].evidence if isinstance(e, SegmentEvidence)]
    assert segments[0].start_s == pytest.approx(2.0, abs=0.05)


def test_setting_the_spectrogram_url_reaches_the_finding() -> None:
    output = audio_detector.analyse(wav(5), score=lambda w: [0.2] * len(w))
    output.assets[0].evidence.url = "/x.png"  # type: ignore[union-attr]
    assert output.findings[0].evidence[-1].url == "/x.png"  # type: ignore[union-attr]


def test_unreadable_audio_is_inconclusive_not_a_guess() -> None:
    output = audio_detector.analyse(b"not audio", score=lambda w: [0.99] * len(w))
    assert output.findings[0].label == Label.INCONCLUSIVE
    assert output.findings[0].warnings == [WarningCode.UNUSABLE_AUDIO]


def test_calibration_is_platt_scaling() -> None:
    assert audio_detector.calibrate(0.8, None) == 0.8
    assert audio_detector.calibrate(0.8, {"a": 1.0, "b": 0.0}) == pytest.approx(0.8)
    assert audio_detector.calibrate(0.8, {"a": 0.5, "b": 0.0}) == pytest.approx(2 / 3)
