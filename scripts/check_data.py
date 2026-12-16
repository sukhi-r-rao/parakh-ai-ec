"""Check a dataset manifest before a training run and print its class balance.

Examples:
    python scripts/check_data.py datasets/asvspoof2019_la/manifest.csv
    python scripts/check_data.py datasets/asvspoof2019_la/manifest.csv \
        --root datasets/raw --decode-sample 2000

Without --root only the manifest itself is checked (columns, labels, splits, groups). With
--root the files are read too: identical files in two splits, and files that do not decode.
Exits with 1 if any check fails.
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ml.common.data.checks import balance_report, imbalance_warnings, run_checks  # noqa: E402
from ml.common.data.manifest import read_manifest  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--root", type=Path, help="folder the manifest paths are relative to")
    parser.add_argument("--decode-sample", type=int, help="open only this many random files")
    args = parser.parse_args()

    samples = read_manifest(args.manifest)
    print(f"{args.manifest}: {len(samples)} samples\n")
    print(balance_report(samples))
    for warning in imbalance_warnings(samples):
        print(f"WARNING {warning}")

    errors = run_checks(samples, args.root, args.decode_sample)
    for error in errors[:50]:
        print(f"ERROR {error}")
    if len(errors) > 50:
        print(f"... and {len(errors) - 50} more")
    print("\nFAILED" if errors else "\nPASSED")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
