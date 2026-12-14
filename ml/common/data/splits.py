"""70 / 15 / 15 by group, seed 42, with held-out generators kept for testing."""

import random

from ml.common.data.manifest import NO_GENERATOR, Sample

SEED = 42


def assign_splits(samples: list[Sample], holdout: frozenset[str] = frozenset()) -> None:
    """Fill in `split`. Samples that already have one keep it (official splits)."""
    unknown = holdout - {sample.generator for sample in samples}
    if unknown or NO_GENERATOR in holdout:
        raise ValueError(f"Cannot hold out: {sorted(unknown) or NO_GENERATOR}")

    # A group with anything from a held-out generator goes wholly to test.
    held = {sample.group_id for sample in samples if sample.generator in holdout}
    decided = {sample.group_id: sample.split for sample in samples if sample.split}
    free = sorted({sample.group_id for sample in samples} - held - set(decided))
    random.Random(SEED).shuffle(free)

    first, second = round(len(free) * 0.70), round(len(free) * 0.85)
    chosen = dict.fromkeys(free[:first], "train")
    chosen.update(dict.fromkeys(free[first:second], "val"))
    chosen.update(dict.fromkeys(free[second:], "test"))
    chosen.update(decided)
    chosen.update(dict.fromkeys(held, "test"))

    for sample in samples:
        sample.split = sample.split or chosen[sample.group_id]


def check_no_leakage(samples: list[Sample], holdout: frozenset[str] = frozenset()) -> None:
    """Raise if a group spans two splits or a held-out generator can be learnt from."""
    seen: dict[str, str] = {}
    for sample in samples:
        if not sample.split:
            raise ValueError(f"{sample.path} has no split")
        if seen.setdefault(sample.group_id, sample.split) != sample.split:
            raise ValueError(f"Group {sample.group_id} is in two splits")
        if sample.generator in holdout and sample.split in {"train", "val"}:
            raise ValueError(f"Held-out generator {sample.generator} is in {sample.split}")
