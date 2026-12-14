import pytest

from app.services import mock_detectors
from ml.common.decision.fusion import (
    VOICE_CLONE_WARNING,
    VOICE_DIFFERENT,
    VOICE_MATCHES,
    VOICE_NOT_ENOUGH,
    fuse,
    voice_check,
)
from ml.common.decision.labels import Label

YES, NO, UNSURE = Label.INDICATORS_DETECTED, Label.NO_STRONG_INDICATORS, Label.INCONCLUSIVE


@pytest.mark.parametrize(
    "labels, expected, disagreement",
    [
        ([YES], YES, False),
        ([YES, UNSURE], YES, False),
        ([YES, NO], YES, True),
        ([NO, NO], NO, False),
        ([NO, UNSURE], UNSURE, False),
        ([UNSURE, UNSURE], UNSURE, False),
        ([], UNSURE, False),
    ],
)
def test_decision_fusion_rules(labels: list[Label], expected: Label, disagreement: bool) -> None:
    assert fuse(labels) == (expected, disagreement)


@pytest.mark.parametrize(
    "speaker, synthetic, label, message",
    [
        (Label.SAME_SPEAKER, NO, NO, VOICE_MATCHES),
        (Label.SAME_SPEAKER, YES, YES, VOICE_CLONE_WARNING),
        (Label.DIFFERENT_SPEAKER, NO, NO, VOICE_DIFFERENT),
        (Label.DIFFERENT_SPEAKER, YES, YES, VOICE_DIFFERENT),
        (UNSURE, YES, UNSURE, VOICE_NOT_ENOUGH),
        (Label.SAME_SPEAKER, UNSURE, UNSURE, VOICE_NOT_ENOUGH),
    ],
)
def test_decision_voice_check_table(
    speaker: Label, synthetic: Label, label: Label, message: str
) -> None:
    assert voice_check(speaker, synthetic) == (label, message)


def test_decision_mock_reaches_every_outcome() -> None:
    digests = [f"{number:012x}" for number in range(3)]
    assert {mock_detectors.outcome(d) for d in digests} == {YES, NO, UNSURE}


def test_decision_mock_results_are_always_marked() -> None:
    output = mock_detectors.video("0" * 64, 4.0, 320, 240, has_audio=True)
    for finding in output.findings:
        assert finding.model_name.startswith("mock_")
        assert "mock_result" in finding.warnings
    assert len([a for a in output.assets if a.kind == "frame"]) == 6
