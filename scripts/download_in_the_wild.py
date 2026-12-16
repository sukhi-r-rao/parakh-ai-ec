"""Download the In-the-Wild deepfake audio dataset (Mueller et al., 2022).

It is a test set only (specification section 7). The file is about 8.2 GB, so the script
asks for --yes before it starts. The link was checked on 15 December 2026; the licence
and the terms on https://deepfake-total.com/in_the_wild are the project owner's to read.

    python scripts/download_in_the_wild.py --yes
    python scripts/make_splits.py in_the_wild datasets/raw/release_in_the_wild
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ml.common.data.download import fetch, safe_extract  # noqa: E402

URL = "https://owncloud.fraunhofer.de/index.php/s/JZgXh0JEAF0elxa/download"
NAME = "release_in_the_wild.zip"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", type=Path, default=ROOT / "datasets" / "raw")
    parser.add_argument("--yes", action="store_true", help="confirm the 8.2 GB download")
    args = parser.parse_args()
    if not args.yes:
        sys.exit("About 8.2 GB. Read the dataset terms, then run again with --yes.")

    archive = fetch(URL, args.out / NAME)
    safe_extract(archive, args.out)
    print(f"Unpacked into {args.out}. Next: scripts/make_splits.py in_the_wild <folder>")


if __name__ == "__main__":
    main()
