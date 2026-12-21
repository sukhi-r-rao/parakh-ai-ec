"""Equal error rate, the audio metric of specification section 8.5."""

import numpy as np
from numpy.typing import ArrayLike


def eer(spoof_scores: ArrayLike, bonafide_scores: ArrayLike) -> tuple[float, float]:
    """Equal error rate and its threshold. A higher score means more likely spoof.

    The rate where spoofs accepted as genuine equal genuine speech flagged as spoof.
    """
    spoof = np.asarray(spoof_scores, dtype=np.float64)
    bonafide = np.asarray(bonafide_scores, dtype=np.float64)
    if spoof.size == 0 or bonafide.size == 0:
        raise ValueError("EER needs at least one spoof and one bona fide score")
    thresholds = np.unique(np.concatenate([spoof, bonafide]))
    spoof, bonafide = np.sort(spoof), np.sort(bonafide)
    # Flag a clip as spoof when score >= threshold.
    miss = np.searchsorted(spoof, thresholds, side="left") / spoof.size  # spoof let through
    false_alarm = 1 - np.searchsorted(bonafide, thresholds, side="left") / bonafide.size
    index = int(np.argmin(np.abs(miss - false_alarm)))
    return float((miss[index] + false_alarm[index]) / 2), float(thresholds[index])
