"""Prepare a downloaded dataset: manifest, duplicate removal and splits.

Examples:
    python scripts/make_splits.py asvspoof2019_la datasets/raw/LA
    python scripts/make_splits.py genimage datasets/raw/genimage --limit 5000 --holdout Midjourney
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ml.common.data.prepare import prepare  # noqa: E402
from ml.common.data.sources import SOURCES  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("dataset", choices=sorted(SOURCES))
    parser.add_argument("folder", type=Path, help="the downloaded dataset")
    parser.add_argument(
        "--root", type=Path, default=ROOT / "datasets" / "raw", help="paths are relative to this"
    )
    parser.add_argument("--out", type=Path, default=ROOT / "datasets")
    parser.add_argument(
        "--holdout", action="append", default=[], help="generator kept out of training"
    )
    parser.add_argument("--limit", type=int, help="most samples per label and generator")
    args = parser.parse_args()

    counts = prepare(
        args.dataset,
        args.folder.resolve(),
        args.root.resolve(),
        args.out,
        frozenset(args.holdout),
        args.limit,
    )
    for (split, label), count in sorted(counts.items()):
        print(f"{split:6} {label:10} {count}")


if __name__ == "__main__":
    main()
