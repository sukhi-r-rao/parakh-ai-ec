"""Remove exact copies of any file and near copies of images, before splitting."""

import csv
import hashlib
import math
from collections import defaultdict
from pathlib import Path

from PIL import Image

from ml.common.data.manifest import Sample

MAX_DISTANCE = 5
# With one more band than the allowed distance, two near copies always share a band.
_BANDS = MAX_DISTANCE + 1
_PRIORITY = {"bench": 0, "test": 1, "val": 2, "train": 3, "": 4}
_COSINES = [[math.cos((2 * x + 1) * u * math.pi / 64) for x in range(32)] for u in range(8)]


def file_hash(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def perceptual_hash(path: Path) -> int:
    """64-bit DCT hash. Similar pictures differ in only a few bits."""
    with Image.open(path) as image:
        small = image.convert("L").resize((32, 32), Image.Resampling.LANCZOS)
        pixels = small.tobytes()  # one byte per greyscale pixel
    rows = [pixels[start : start + 32] for start in range(0, 1024, 32)]
    partial = [
        [sum(c * p for c, p in zip(cos, row, strict=True)) for cos in _COSINES] for row in rows
    ]
    low = [sum(cos[y] * partial[y][u] for y in range(32)) for cos in _COSINES for u in range(8)]
    median = sorted(low)[32]
    return sum(1 << bit for bit, value in enumerate(low) if value > median)


def _bands(value: int) -> list[tuple[int, int]]:
    width = 64 // _BANDS + 1
    return [(band, value >> (band * width) & ((1 << width) - 1)) for band in range(_BANDS)]


def remove_duplicates(
    samples: list[Sample], root: Path
) -> tuple[list[Sample], list[tuple[Sample, str]]]:
    """Return the samples to keep, and those removed with the reason.

    Of two copies, the one in the more protected split stays (test before train), so
    a test item is never left in training.
    """
    hashes = {sample.sample_id: file_hash(root / sample.path) for sample in samples}
    labels: dict[str, set[str]] = defaultdict(set)
    for sample in samples:
        labels[hashes[sample.sample_id]].add(sample.label)

    kept: list[Sample] = []
    removed: list[tuple[Sample, str]] = []
    exact: dict[str, str] = {}
    near: dict[tuple[int, int], list[tuple[int, str]]] = defaultdict(list)

    for sample in sorted(samples, key=lambda item: (_PRIORITY[item.split], item.path)):
        digest = hashes[sample.sample_id]
        if len(labels[digest]) > 1:
            removed.append((sample, "identical file has another label"))
            continue
        if digest in exact:
            removed.append((sample, f"exact duplicate of {exact[digest]}"))
            continue
        if sample.modality == "image":
            value = perceptual_hash(root / sample.path)
            twin = next(
                (
                    path
                    for key in _bands(value)
                    for other, path in near.get(key, ())
                    if (value ^ other).bit_count() <= MAX_DISTANCE
                ),
                None,
            )
            if twin:
                removed.append((sample, f"near duplicate of {twin}"))
                continue
            for key in _bands(value):
                near[key].append((value, sample.path))
        exact[digest] = sample.path
        kept.append(sample)
    return sorted(kept, key=lambda item: item.path), removed


def write_removed(path: Path, removed: list[tuple[Sample, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["path", "reason"])
        writer.writerows((sample.path, reason) for sample, reason in removed)
