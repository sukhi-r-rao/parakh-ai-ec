"""Data preparation and the split leakage rules (specification section 7)."""

import random
from pathlib import Path

import pytest
from PIL import Image

from ml.common.data.dedup import MAX_DISTANCE, perceptual_hash, remove_duplicates
from ml.common.data.manifest import COLUMNS, Sample, read_manifest, write_manifest
from ml.common.data.prepare import prepare, take
from ml.common.data.splits import assign_splits, check_no_leakage


def picture(path: Path, seed: int, size: int = 128) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    noise = random.Random(seed)
    image = Image.new("L", (8, 8))
    image.putdata([noise.randrange(256) for _ in range(64)])
    image.resize((size, size), Image.Resampling.BICUBIC).save(path)


def sample(name: str, group: str, generator: str = "none", **changes) -> Sample:
    label = "bonafide" if generator == "none" else "spoof"
    values = {"sample_id": name, "modality": "audio", "path": f"{name}.wav", "label": label}
    return Sample(**values, source_dataset="t", generator=generator, group_id=group, **changes)


def speakers() -> list[Sample]:
    return [
        sample(f"s{s}_{i}", f"spk{s}", "tool_a" if i else "none")
        for s in range(20)
        for i in range(3)
    ]


def test_manifest_columns_and_round_trip(tmp_path: Path) -> None:
    assert ",".join(COLUMNS) == (
        "sample_id,modality,path,label,source_dataset,generator,language,"
        "speaker_or_identity,group_id,transform,split"
    )
    rows = [sample("a", "g", split="train")]
    write_manifest(tmp_path / "m.csv", rows)
    assert read_manifest(tmp_path / "m.csv") == rows


def test_manifest_refuses_other_classes() -> None:
    with pytest.raises(ValueError, match="not a audio label"):
        Sample("a", "audio", "a.wav", "fake", "t")


def test_split_keeps_groups_together_in_the_right_ratio() -> None:
    rows = speakers()
    assign_splits(rows)
    check_no_leakage(rows)
    groups = {row.group_id: row.split for row in rows}
    assert [list(groups.values()).count(split) for split in ("train", "val", "test")] == [14, 3, 3]


def test_split_is_the_same_every_time() -> None:
    first, second = speakers(), list(reversed(speakers()))
    assign_splits(first)
    assign_splits(second)
    assert {r.sample_id: r.split for r in first} == {r.sample_id: r.split for r in second}


def test_held_out_generator_is_never_learnt_from() -> None:
    rows = speakers() + [sample("new", "spk0", "tool_b")]
    assign_splits(rows, frozenset({"tool_b"}))
    check_no_leakage(rows, frozenset({"tool_b"}))
    assert {row.split for row in rows if row.group_id == "spk0"} == {"test"}
    with pytest.raises(ValueError, match="Cannot hold out"):
        assign_splits(speakers(), frozenset({"misspelt"}))


def test_leakage_is_detected() -> None:
    with pytest.raises(ValueError, match="two splits"):
        check_no_leakage([sample("a", "g", split="train"), sample("b", "g", split="test")])


def test_near_copies_are_removed_and_the_test_item_stays(tmp_path: Path) -> None:
    picture(tmp_path / "a.png", 1)
    picture(tmp_path / "b.png", 1, size=96)
    picture(tmp_path / "c.png", 2)
    assert (
        perceptual_hash(tmp_path / "a.png") ^ perceptual_hash(tmp_path / "c.png")
    ).bit_count() > MAX_DISTANCE
    rows = [
        Sample("a", "image", "a.png", "real", "t", group_id="a", split="train"),
        Sample("b", "image", "b.png", "real", "t", group_id="b", split="test"),
        Sample("c", "image", "c.png", "real", "t", group_id="c"),
    ]
    kept, removed = remove_duplicates(rows, tmp_path)
    assert [row.sample_id for row in kept] == ["b", "c"]
    assert [(row.sample_id, reason) for row, reason in removed] == [
        ("a", "near duplicate of b.png")
    ]


def test_identical_files_with_two_labels_are_both_removed(tmp_path: Path) -> None:
    (tmp_path / "a.wav").write_bytes(b"same")
    (tmp_path / "b.wav").write_bytes(b"same")
    kept, removed = remove_duplicates([sample("a", "g1"), sample("b", "g2", "tool_a")], tmp_path)
    assert kept == [] and len(removed) == 2


def test_limit_applies_to_each_label_and_generator() -> None:
    assert len(take(speakers(), 5)) == 10


def test_genimage_folder_to_manifest(tmp_path: Path) -> None:
    seed = 0
    for generator in ("Midjourney", "glide", "ADM"):
        for kind in ("ai", "nature"):
            for number in range(8):
                seed += 1
                picture(tmp_path / "raw/gi" / generator / "train" / kind / f"{number}.png", seed)
    counts = prepare(
        "genimage", tmp_path / "raw/gi", tmp_path / "raw", tmp_path, frozenset({"ADM"})
    )
    rows = read_manifest(tmp_path / "genimage" / "manifest.csv")
    assert sum(counts.values()) == len(rows) > 40
    assert {row.split for row in rows if row.generator == "ADM"} == {"test"}
    assert rows[0].path.startswith("gi/")
    assert (tmp_path / "genimage" / "removed.csv").read_text().startswith("path,reason")


def test_asvspoof_keeps_official_splits(tmp_path: Path) -> None:
    la = tmp_path / "LA"
    (la / "ASVspoof2019_LA_cm_protocols").mkdir(parents=True)
    for number, (part, protocol) in enumerate(
        (("train", "train.trn"), ("dev", "dev.trl"), ("eval", "eval.trl"))
    ):
        audio = la / f"ASVspoof2019_LA_{part}" / "flac"
        audio.mkdir(parents=True)
        lines = []
        for key, system in (("bonafide", "-"), ("spoof", "A04")):
            name = f"{part}_{key}"
            (audio / f"{name}.flac").write_bytes(name.encode())
            lines.append(f"LA_{number} {name} - {system} {key}")
        (la / "ASVspoof2019_LA_cm_protocols" / f"ASVspoof2019.LA.cm.{protocol}.txt").write_text(
            "\n".join(lines)
        )
    prepare("asvspoof2019_la", la, tmp_path, tmp_path / "out")
    rows = read_manifest(tmp_path / "out/asvspoof2019_la/manifest.csv")
    assert {(row.sample_id.split("_")[0], row.split) for row in rows} == {
        ("train", "train"),
        ("dev", "val"),
        ("eval", "test"),
    }


def test_in_the_wild_is_only_for_testing(tmp_path: Path) -> None:
    (tmp_path / "0.wav").write_bytes(b"one")
    (tmp_path / "1.wav").write_bytes(b"two")
    (tmp_path / "meta.csv").write_text("file,speaker,label\n0.wav,A,bona-fide\n1.wav,A,spoof\n")
    counts = prepare("in_the_wild", tmp_path, tmp_path, tmp_path / "out")
    assert counts == {("test", "bonafide"): 1, ("test", "spoof"): 1}


def test_missing_files_stop_the_run(tmp_path: Path) -> None:
    (tmp_path / "meta.csv").write_text("file,speaker,label\ngone.wav,A,spoof\n")
    with pytest.raises(FileNotFoundError):
        prepare("in_the_wild", tmp_path, tmp_path, tmp_path / "out")
