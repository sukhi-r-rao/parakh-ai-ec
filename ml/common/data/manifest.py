"""The manifest format: one CSV per dataset."""

import csv
from dataclasses import asdict, dataclass, fields
from pathlib import Path

LABELS = {
    "audio": {"bonafide", "spoof"},
    "image": {"real", "generated"},
    "video": {"real", "manipulated"},
    "text": {"human", "ai"},
}
SPLITS = {"", "train", "val", "test", "bench"}
# Generator of a genuine item.
NO_GENERATOR = "none"


@dataclass
class Sample:
    """One row. Column names and order come from the specification."""

    sample_id: str
    modality: str
    path: str
    label: str
    source_dataset: str
    generator: str = NO_GENERATOR
    language: str = ""
    speaker_or_identity: str = ""
    group_id: str = ""
    transform: str = "none"
    split: str = ""

    def __post_init__(self) -> None:
        if self.label not in LABELS.get(self.modality, set()):
            raise ValueError(f"{self.path}: {self.label!r} is not a {self.modality} label")
        if self.split not in SPLITS:
            raise ValueError(f"{self.path}: unknown split {self.split!r}")


COLUMNS = [field.name for field in fields(Sample)]


def write_manifest(path: Path, samples: list[Sample]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(asdict(sample) for sample in samples)


def read_manifest(path: Path) -> list[Sample]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != COLUMNS:
            raise ValueError(f"{path}: columns must be {','.join(COLUMNS)}")
        return [Sample(**row) for row in reader]
