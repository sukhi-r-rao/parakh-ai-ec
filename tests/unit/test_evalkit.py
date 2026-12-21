"""Evaluation helpers: EER speed-up, bootstrap interval, clip selection, per-generator results."""

import numpy as np
import pytest

from ml.audio.evalkit import (
    WINDOW_SAMPLES,
    eer_interval,
    pick_clips,
    summarise,
    windows_for,
)
from ml.audio.metrics import eer
from ml.audio.preprocess import SAMPLE_RATE, AudioRejected
from ml.common.data.manifest import Sample


def naive_eer(spoof: np.ndarray, bonafide: np.ndarray) -> float:
    best = None
    for t in np.unique(np.concatenate([spoof, bonafide])):
        miss, alarm = (spoof < t).mean(), (bonafide >= t).mean()
        if best is None or abs(miss - alarm) < best[0]:
            best = (abs(miss - alarm), (miss + alarm) / 2)
    assert best is not None
    return float(best[1])


def test_fast_eer_matches_the_plain_definition() -> None:
    generator = np.random.default_rng(3)
    spoof = generator.normal(1.0, 1.0, 300)
    bonafide = generator.normal(-1.0, 1.0, 120)
    assert eer(spoof, bonafide)[0] == pytest.approx(naive_eer(spoof, bonafide))


def test_eer_of_perfectly_separated_scores_is_zero() -> None:
    assert eer([0.9, 0.8, 0.95], [0.1, 0.2, 0.05])[0] == 0.0


def test_interval_brackets_the_estimate_and_is_repeatable() -> None:
    generator = np.random.default_rng(5)
    spoof, bonafide = generator.normal(1, 1, 400), generator.normal(-1, 1, 400)
    low, high = eer_interval(spoof, bonafide, repeats=100, seed=1)
    assert low <= eer(spoof, bonafide)[0] <= high
    assert (low, high) == eer_interval(spoof, bonafide, repeats=100, seed=1)


def make_samples() -> list[Sample]:
    rows = []
    for i in range(30):
        label = "bonafide" if i % 5 == 0 else "spoof"
        rows.append(
            Sample(
                f"s{i}", "audio", f"a/{i}.flac", label, "t",
                generator="none" if label == "bonafide" else f"A0{i % 3 + 1}",
                split="test" if i < 20 else "val",
            )
        )  # fmt: skip
    return rows


def test_pick_clips_keeps_only_the_split_and_samples_repeatably() -> None:
    samples = make_samples()
    assert {s.split for s in pick_clips(samples, "test", None, 1)} == {"test"}
    first = pick_clips(samples, "test", 8, seed=2)
    assert len(first) == 8
    assert [s.sample_id for s in first] == [s.sample_id for s in pick_clips(samples, "test", 8, 2)]
    assert len(pick_clips(samples, "val", 50, 2)) == 10  # a limit above the size keeps all


def tone(seconds: float) -> np.ndarray:
    t = np.arange(int(seconds * SAMPLE_RATE)) / SAMPLE_RATE
    return (0.3 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)


def test_first_window_is_exactly_four_seconds_and_short_clips_repeat() -> None:
    assert windows_for(tone(9), "first", 8).shape == (1, WINDOW_SAMPLES)
    short = windows_for(tone(1.5), "first", 8)
    assert short.shape == (1, WINDOW_SAMPLES)
    assert np.allclose(short[0, : len(tone(1.5))], tone(1.5))


def test_clip_scoring_uses_the_product_windows_and_caps_their_number() -> None:
    windows = windows_for(tone(12), "clip", max_windows=8)
    assert windows.shape[1] == WINDOW_SAMPLES
    assert 1 < len(windows) <= 8
    assert len(windows_for(tone(60), "clip", max_windows=5)) <= 5


def test_clip_scoring_refuses_what_the_product_refuses() -> None:
    with pytest.raises(AudioRejected):
        windows_for(tone(0.5), "clip", 8)
    with pytest.raises(ValueError):
        windows_for(tone(3), "nonsense", 8)


def test_summary_reports_each_generator_against_all_bona_fide() -> None:
    generator = np.random.default_rng(1)
    rows = [{"label": "bonafide", "generator": "none", "score": float(s)}
            for s in generator.uniform(0.0, 0.4, 60)]  # fmt: skip
    for name, low in (("A07", 0.5), ("A08", 0.1)):
        rows += [{"label": "spoof", "generator": name, "score": float(s)}
                 for s in generator.uniform(low, 1.0, 60)]  # fmt: skip
    rows += [{"label": "spoof", "generator": "A09", "score": 0.9}] * 3  # too few to report
    result = summarise(rows, rejected=4, repeats=20)
    assert result["n_spoof"] == 123 and result["n_bonafide"] == 60 and result["n_rejected"] == 4
    assert set(result["per_generator"]) == {"A07", "A08"}
    assert result["per_generator"]["A07"]["eer"] < result["per_generator"]["A08"]["eer"]
    low, high = result["ci95"]
    assert low <= result["eer"] <= high
