"""Read a dataset, remove duplicates, split it and write its two CSV files."""

import random
from collections import Counter
from pathlib import Path

from ml.common.data.dedup import remove_duplicates, write_removed
from ml.common.data.manifest import Sample, write_manifest
from ml.common.data.sources import SOURCES
from ml.common.data.splits import SEED, assign_splits, check_no_leakage


def take(samples: list[Sample], limit: int) -> list[Sample]:
    """At most `limit` samples of each label and generator, chosen by the fixed seed."""
    kinds: dict[tuple[str, str], list[Sample]] = {}
    for sample in sorted(samples, key=lambda item: item.path):
        kinds.setdefault((sample.label, sample.generator), []).append(sample)
    chooser = random.Random(SEED)
    return [s for group in kinds.values() for s in chooser.sample(group, min(limit, len(group)))]


def prepare(
    name: str,
    folder: Path,
    root: Path,
    out: Path,
    holdout: frozenset[str] = frozenset(),
    limit: int | None = None,
) -> Counter[tuple[str, str]]:
    """Write <out>/<name>/{manifest,removed}.csv and return counts by split and label."""
    samples = SOURCES[name](folder, root)
    if not samples:
        raise ValueError(f"No {name} files found in {folder}")
    if limit:
        samples = take(samples, limit)
    kept, removed = remove_duplicates(samples, root)
    assign_splits(kept, holdout)
    check_no_leakage(kept, holdout)
    write_manifest(out / name / "manifest.csv", kept)
    write_removed(out / name / "removed.csv", removed)
    return Counter((sample.split, sample.label) for sample in kept)
