"""Internal status values (specification section 13.6 and 8.4)."""

from enum import StrEnum


class Label(StrEnum):
    INDICATORS_DETECTED = "indicators_detected"
    NO_STRONG_INDICATORS = "no_strong_indicators"
    INCONCLUSIVE = "inconclusive"
    FAILED = "failed"
    # Used only by the speaker-match finding of the family voice check.
    SAME_SPEAKER = "same_speaker"
    DIFFERENT_SPEAKER = "different_speaker"
