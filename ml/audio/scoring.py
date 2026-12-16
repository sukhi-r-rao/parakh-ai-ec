"""Turn window scores into the clip result (specification section 8.3)."""

import math
from dataclasses import dataclass

from ml.audio.preprocess import Window

TOP_SHARE = 0.30
TOP_WINDOWS = 3


@dataclass
class ScoredWindow:
    start_s: float
    end_s: float
    score: float  # calibrated probability of spoof


def clip_score(scores: list[float]) -> float:
    """Mean of the top 30% of window scores (at least one window)."""
    if not scores:
        raise ValueError("A clip needs at least one window score")
    count = max(1, math.ceil(len(scores) * TOP_SHARE))
    best = sorted(scores, reverse=True)[:count]
    return sum(best) / len(best)


def score_windows(windows: list[Window], scores: list[float]) -> list[ScoredWindow]:
    if len(windows) != len(scores):
        raise ValueError("One score is needed for each window")
    return [ScoredWindow(w.start_s, w.end_s, s) for w, s in zip(windows, scores, strict=True)]


def top_windows(scored: list[ScoredWindow], count: int = TOP_WINDOWS) -> list[ScoredWindow]:
    """The highest-scoring windows, best first (earlier first on a tie)."""
    return sorted(scored, key=lambda item: (-item.score, item.start_s))[:count]
