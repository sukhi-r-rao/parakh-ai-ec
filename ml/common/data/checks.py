"""Checks to run on a manifest before every training run (specification section 21).

Manifest columns and labels are checked when the file is read (`read_manifest`). This
module adds the checks that need the whole table or the files: no group in two splits,
no identical file in two splits, files that decode, and a class balance report.
"""

import random
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image

from ml.common.data.dedup import file_hash
from ml.common.data.manifest import Sample
from ml.common.data.splits import SEED

# A class below this share of a split is reported as a warning, not an error.
MIN_CLASS_SHARE = 0.10


def group_leaks(samples: list[Sample]) -> list[str]:
    """Groups found in more than one split."""
    splits: dict[str, set[str]] = defaultdict(set)
    for sample in samples:
        splits[sample.group_id].add(sample.split)
    return [
        f"group {group} is in {', '.join(sorted(found))}"
        for group, found in sorted(splits.items())
        if len(found) > 1
    ]


def duplicates_across_splits(samples: list[Sample], root: Path) -> list[str]:
    """Identical files placed in different splits."""
    seen: dict[str, Sample] = {}
    problems = []
    for sample in samples:
        digest = file_hash(root / sample.path)
        first = seen.setdefault(digest, sample)
        if first.split != sample.split:
            problems.append(
                f"{sample.path} ({sample.split}) is identical to {first.path} ({first.split})"
            )
    return problems


def decodes(sample: Sample, root: Path) -> bool:
    """True if the file opens. Images are read with Pillow, audio and video with ffprobe."""
    path = root / sample.path
    try:
        if sample.modality == "image":
            with Image.open(path) as image:
                image.load()
            return True
        if sample.modality in {"audio", "video"}:
            result = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", str(path)],
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
            return result.returncode == 0 and "codec_type" in result.stdout
    except (OSError, subprocess.TimeoutExpired):
        return False
    return path.is_file()  # text and anything else: the file must exist


def undecodable(samples: list[Sample], root: Path, sample_size: int | None = None) -> list[str]:
    """Files that do not decode. `sample_size` checks a fixed random subset (seed 42)."""
    chosen = samples
    if sample_size is not None and sample_size < len(samples):
        chosen = random.Random(SEED).sample(samples, sample_size)
    return [f"{item.path} does not decode" for item in chosen if not decodes(item, root)]


def class_balance(samples: list[Sample]) -> dict[str, dict[str, int]]:
    """Counts of each label inside each split."""
    table: dict[str, Counter[str]] = defaultdict(Counter)
    for sample in samples:
        table[sample.split or "(none)"][sample.label] += 1
    return {split: dict(sorted(counts.items())) for split, counts in sorted(table.items())}


def balance_report(samples: list[Sample]) -> str:
    """A plain-text table of labels per split and of generators, for the results page."""
    lines = []
    for split, counts in class_balance(samples).items():
        total = sum(counts.values())
        parts = ", ".join(f"{label} {n} ({n / total:.0%})" for label, n in counts.items())
        lines.append(f"{split:6} {total:>7}  {parts}")
    generators = Counter(s.generator for s in samples if s.generator != "none")
    if generators:
        lines.append("")
        lines.append("generators: " + ", ".join(f"{g} {n}" for g, n in sorted(generators.items())))
    return "\n".join(lines)


def imbalance_warnings(samples: list[Sample]) -> list[str]:
    """Splits where one label is rarer than MIN_CLASS_SHARE of the split."""
    warnings = []
    for split, counts in class_balance(samples).items():
        total = sum(counts.values())
        for label, n in counts.items():
            if n / total < MIN_CLASS_SHARE:
                warnings.append(f"{split}: {label} is only {n / total:.1%} of {total} samples")
    return warnings


def run_checks(
    samples: list[Sample],
    root: Path | None = None,
    decode_sample: int | None = None,
) -> list[str]:
    """Every error found. Checks that read files need `root`."""
    errors = [f"{s.path} has no split" for s in samples if not s.split]
    errors += group_leaks(samples)
    ids = Counter(s.sample_id for s in samples)
    errors += [f"sample_id {name} is used {n} times" for name, n in ids.items() if n > 1]
    if root is not None:
        errors += duplicates_across_splits(samples, root)
        errors += undecodable(samples, root, decode_sample)
    return errors
