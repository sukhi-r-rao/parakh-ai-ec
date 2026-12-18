"""Helpers for measuring a trained audio detector (specification sections 8.5 and 7).

Pure NumPy, so it is tested without PyTorch. The model run itself is in `evaluate.py`.
"""

import random
from typing import Any

import numpy as np
from numpy.typing import ArrayLike, NDArray

from ml.audio.metrics import eer
from ml.audio.preprocess import SAMPLE_RATE, WINDOW_SECONDS, prepare
from ml.common.data.manifest import NO_GENERATOR, Sample

WINDOW_SAMPLES = int(WINDOW_SECONDS * SAMPLE_RATE)  # what the model reads at once
SCORINGS = ("first", "clip")
MIN_PER_GENERATOR = 20  # fewer spoof clips than this make a per-generator EER meaningless


def pick_clips(samples: list[Sample], split: str, limit: int | None, seed: int) -> list[Sample]:
    """The clips of one split, or a random sample of them (the same sample for the same seed)."""
    chosen = [s for s in samples if s.split == split]
    if limit and limit < len(chosen):
        chosen = random.Random(seed).sample(chosen, limit)
    return chosen


def windows_for(audio: NDArray[np.float32], scoring: str, max_windows: int) -> NDArray[np.float32]:
    """The 4-second windows the model scores for one clip, shape (count, WINDOW_SAMPLES).

    "first": the raw first 4 seconds, as validation did during training.
    "clip": the product path of section 8.1 (trim silence, normalise, 4 s windows with a 2 s
    hop). It raises AudioRejected when the product would refuse the clip. A clip with more
    than `max_windows` windows keeps evenly spaced ones, to bound memory.
    """
    if scoring == "first":
        if len(audio) < WINDOW_SAMPLES:
            audio = np.tile(audio, WINDOW_SAMPLES // len(audio) + 1)
        return audio[None, :WINDOW_SAMPLES].astype(np.float32)
    if scoring != "clip":
        raise ValueError(f"scoring must be one of {SCORINGS}")
    windows = [w.samples for w in prepare(audio).windows]
    if len(windows) > max_windows:
        keep = np.unique(np.linspace(0, len(windows) - 1, max_windows).round().astype(int))
        windows = [windows[i] for i in keep]
    return np.stack(windows).astype(np.float32)


def eer_interval(
    spoof: ArrayLike, bonafide: ArrayLike, repeats: int = 200, seed: int = 0
) -> tuple[float, float]:
    """A 95% bootstrap interval for the EER: resample each class with replacement."""
    spoof_scores = np.asarray(spoof, dtype=np.float64)
    bonafide_scores = np.asarray(bonafide, dtype=np.float64)
    generator = np.random.default_rng(seed)
    rates = []
    for _ in range(repeats):
        s = generator.choice(spoof_scores, spoof_scores.size)
        b = generator.choice(bonafide_scores, bonafide_scores.size)
        rates.append(eer(s, b)[0])
    low, high = np.percentile(rates, [2.5, 97.5])
    return float(low), float(high)


def summarise(rows: list[dict[str, Any]], rejected: int = 0, repeats: int = 200) -> dict[str, Any]:
    """EER overall and per generator from rows of {label, generator, score}."""
    spoof = [r["score"] for r in rows if r["label"] == "spoof"]
    bonafide = [r["score"] for r in rows if r["label"] == "bonafide"]
    rate, threshold = eer(spoof, bonafide)
    low, high = eer_interval(spoof, bonafide, repeats)
    per_generator = {}
    for name in sorted({r["generator"] for r in rows} - {NO_GENERATOR}):
        scores = [r["score"] for r in rows if r["label"] == "spoof" and r["generator"] == name]
        if len(scores) >= MIN_PER_GENERATOR:
            per_generator[name] = {"eer": eer(scores, bonafide)[0], "n_spoof": len(scores)}
    return {
        "eer": rate,
        "ci95": [low, high],
        "threshold": threshold,
        "n_spoof": len(spoof),
        "n_bonafide": len(bonafide),
        "n_rejected": rejected,
        "per_generator": per_generator,
    }
