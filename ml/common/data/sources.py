"""Turn a downloaded dataset into samples.

Each reader follows the layout the dataset is published in, and stops with an error
when it finds something else. Paths are stored relative to the data root.
"""

import csv
from collections.abc import Callable
from pathlib import Path

from ml.common.data.manifest import NO_GENERATOR, Sample

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def _relative(path: Path, root: Path) -> str:
    if not path.is_file():
        raise FileNotFoundError(f"Listed in the dataset but missing: {path}")
    return path.relative_to(root).as_posix()


def asvspoof2019_la(folder: Path, root: Path) -> list[Sample]:
    """ASVspoof 2019 logical access. Its official splits are kept."""
    parts = {
        "train": ("train.trn", "train"),
        "dev": ("dev.trl", "val"),
        "eval": ("eval.trl", "test"),
    }
    samples = []
    for name, (protocol, split) in parts.items():
        listing = folder / "ASVspoof2019_LA_cm_protocols" / f"ASVspoof2019.LA.cm.{protocol}.txt"
        audio = folder / f"ASVspoof2019_LA_{name}" / "flac"
        for line in listing.read_text(encoding="utf-8").splitlines():
            speaker, file, _, system, key = line.split()
            samples.append(
                Sample(
                    sample_id=file,
                    modality="audio",
                    path=_relative(audio / f"{file}.flac", root),
                    label=key,
                    source_dataset="asvspoof2019_la",
                    generator=NO_GENERATOR if system == "-" else system,
                    language="en",
                    speaker_or_identity=speaker,
                    group_id=f"asv19_{speaker}",
                    split=split,
                )
            )
    return samples


def in_the_wild(folder: Path, root: Path) -> list[Sample]:
    """In-the-Wild: a test set only (specification section 7)."""
    with (folder / "meta.csv").open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    labels = {"bona-fide": "bonafide", "spoof": "spoof"}
    return [
        Sample(
            sample_id=f"itw_{Path(row['file']).stem}",
            modality="audio",
            path=_relative(folder / row["file"], root),
            label=labels[row["label"]],
            source_dataset="in_the_wild",
            # The dataset does not say which tools made the fakes.
            generator=NO_GENERATOR if row["label"] == "bona-fide" else "unknown",
            language="en",
            speaker_or_identity=row["speaker"],
            group_id=f"itw_{row['speaker']}",
            split="test",
        )
        for row in rows
    ]


def genimage(folder: Path, root: Path) -> list[Sample]:
    """GenImage: <generator>/{train,val}/{ai,nature}/<image>."""
    labels = {"ai": "generated", "nature": "real"}
    samples = []
    for path in sorted(folder.rglob("*")):
        if path.suffix.lower() not in IMAGE_SUFFIXES or path.parent.name not in labels:
            continue
        inside = path.relative_to(folder)
        if len(inside.parts) != 4:
            raise ValueError(f"Unexpected GenImage layout: {inside}")
        generator = inside.parts[0] if path.parent.name == "ai" else NO_GENERATOR
        name = "genimage_" + "_".join(inside.with_suffix("").parts)
        samples.append(
            Sample(
                sample_id=name,
                modality="image",
                path=_relative(path, root),
                label=labels[path.parent.name],
                source_dataset="genimage",
                generator=generator,
                group_id=name,
            )
        )
    return samples


SOURCES: dict[str, Callable[[Path, Path], list[Sample]]] = {
    "asvspoof2019_la": asvspoof2019_la,
    "in_the_wild": in_the_wild,
    "genimage": genimage,
}
