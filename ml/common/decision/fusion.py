"""Rule-based combination of findings. No learned fusion (specification section 13.4)."""

from collections.abc import Sequence

from ml.common.decision.labels import Label

VOICE_MATCHES = (
    "Voice matches and no synthetic indicators were found. Still verify important requests."
)
VOICE_CLONE_WARNING = (
    "The voice resembles the person but shows synthetic speech indicators. "
    "It may be a voice clone. Call back on a known number."
)
VOICE_DIFFERENT = "The voice does not match the reference sample."
VOICE_NOT_ENOUGH = "Not enough evidence. Try a longer, clearer sample."


def fuse(labels: Sequence[Label]) -> tuple[Label, bool]:
    """Combine detector findings into ``(overall label, findings disagree)``.

    The specification does not cover "no strong indicators" mixed with
    "inconclusive". That case stays inconclusive, so the result never reassures
    more than the evidence allows.
    """
    detected = Label.INDICATORS_DETECTED in labels
    clear = Label.NO_STRONG_INDICATORS in labels
    if detected:
        return Label.INDICATORS_DETECTED, clear
    if labels and all(label == Label.NO_STRONG_INDICATORS for label in labels):
        return Label.NO_STRONG_INDICATORS, False
    return Label.INCONCLUSIVE, False


def voice_check(speaker: Label, synthetic: Label) -> tuple[Label, str]:
    """The fixed table of section 8.4: ``(overall label, message shown)``."""
    if Label.INCONCLUSIVE in (speaker, synthetic):
        return Label.INCONCLUSIVE, VOICE_NOT_ENOUGH
    if speaker == Label.DIFFERENT_SPEAKER:
        return synthetic, VOICE_DIFFERENT
    if synthetic == Label.INDICATORS_DETECTED:
        return synthetic, VOICE_CLONE_WARNING
    return synthetic, VOICE_MATCHES
