"""Measure a trained checkpoint on one split of a manifest (specification sections 8.5 and 7).

    python -m ml.audio.evaluate --manifest datasets/asvspoof2019_la/manifest.csv \
        --root /kaggle/working/raw --checkpoint run1/best.pt --split test \
        --scoring clip --out results/test_clip_clean

Writes `<out>.json` (EER with a 95% interval, per generator) and `<out>.csv` (every score,
kept so a later stage can calibrate on the validation scores).

--scoring first  scores the raw first 4 seconds, as validation did during training.
--scoring clip   scores the clip the way the product will: silence trimmed, volume
                 normalised, 4 s windows, clip score = mean of the top 30% of windows.
--whatsapp       first re-encodes every clip as a WhatsApp voice note (Opus, 16-24 kbit/s).

Use the test split once per finished model. Never tune anything on it (section 7).
"""

import argparse
import csv
import json
import random
import tempfile
import time
from pathlib import Path
from typing import Any

import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset

from ml.audio.evalkit import SCORINGS, pick_clips, summarise, windows_for
from ml.audio.preprocess import AudioRejected, decode
from ml.audio.scoring import clip_score
from ml.audio.ssl_aasist import Model, SSLModel
from ml.common.data.manifest import Sample, read_manifest
from ml.common.whatsapp_sim import simulate_audio

SPOOF = 1  # class index; bona fide is 0
CHUNK = 32  # windows per forward pass


def read_audio(path: Path, whatsapp: bool, seed: int) -> np.ndarray:
    """Decode a file as the product does (FFmpeg, mono, 16 kHz), optionally re-encoded first."""
    if not whatsapp:
        return decode(path.read_bytes())
    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / "voice-note.ogg"
        simulate_audio(path, target, random.Random(seed))
        return decode(target.read_bytes())


class ClipSet(Dataset):  # type: ignore[type-arg]
    def __init__(
        self, samples: list[Sample], root: Path, scoring: str, whatsapp: bool, max_windows: int
    ):
        self.samples, self.root = samples, root
        self.scoring, self.whatsapp, self.max_windows = scoring, whatsapp, max_windows

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, index: int) -> tuple[int, np.ndarray | None, str]:
        path = self.root / self.samples[index].path
        try:
            audio = read_audio(path, self.whatsapp, seed=42 + index)
            return index, windows_for(audio, self.scoring, self.max_windows), ""
        except AudioRejected as error:
            return index, None, error.code
        except (OSError, RuntimeError) as error:  # a file the codec could not handle
            return index, None, type(error).__name__


def keep_lists(batch: list[Any]) -> list[Any]:
    return batch


def load_model(checkpoint: Path, device: str, frontend: str | None) -> Model:
    model = Model(SSLModel(frontend) if frontend else None)
    state = torch.load(checkpoint, map_location="cpu")
    model.load_state_dict(state.get("model", state))
    return model.to(device).eval()


def score_clips(
    model: Model,
    loader: DataLoader,  # type: ignore[type-arg]
    samples: list[Sample],
    device: str,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    rows: list[dict[str, Any]] = []
    rejected: dict[str, int] = {}
    started = time.monotonic()
    with torch.no_grad():
        for batch in loader:
            kept = [(i, w) for i, w, _ in batch if w is not None]
            for _, w, code in batch:
                if w is None:
                    rejected[code] = rejected.get(code, 0) + 1
            if not kept:
                continue
            stacked = torch.from_numpy(np.concatenate([w for _, w in kept]))
            probabilities = []
            for start in range(0, len(stacked), CHUNK):
                part = stacked[start : start + CHUNK].to(device)
                with torch.autocast(
                    device_type=device, dtype=torch.float16, enabled=device == "cuda"
                ):
                    logits = model(part)
                probabilities.extend(torch.softmax(logits.float(), dim=1)[:, SPOOF].cpu().tolist())
            cursor = 0
            for index, windows in kept:
                scores = probabilities[cursor : cursor + len(windows)]
                cursor += len(windows)
                sample = samples[index]
                row = {"sample_id": sample.sample_id, "label": sample.label}
                row.update(generator=sample.generator, score=clip_score(scores))
                rows.append(row)
            if len(rows) % 500 < len(batch):
                minutes = (time.monotonic() - started) / 60
                print(f"{len(rows)} clips scored ({minutes:.1f} min)", flush=True)
    return rows, rejected


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--split", default="test", choices=["train", "val", "test", "bench"])
    parser.add_argument("--scoring", default="clip", choices=SCORINGS)
    parser.add_argument("--whatsapp", action="store_true")
    parser.add_argument("--max-clips", type=int, help="score a random sample of this many clips")
    parser.add_argument("--sample-seed", type=int, default=7)
    parser.add_argument("--max-windows", type=int, default=8)
    parser.add_argument("--batch-size", type=int, default=8, help="clips per step")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--frontend", default=None, help="Hugging Face name; default XLS-R 300M")
    parser.add_argument("--out", type=Path, required=True, help="path without extension")
    args = parser.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    samples = pick_clips(read_manifest(args.manifest), args.split, args.max_clips, args.sample_seed)
    if not samples:
        raise SystemExit(f"No clips in split {args.split!r} of {args.manifest}")
    model = load_model(args.checkpoint, device, args.frontend)
    loader = DataLoader(
        ClipSet(samples, args.root, args.scoring, args.whatsapp, args.max_windows),
        batch_size=args.batch_size,
        num_workers=args.workers,
        collate_fn=keep_lists,
    )

    started = time.monotonic()
    rows, rejected = score_clips(model, loader, samples, device)
    summary = summarise(rows, sum(rejected.values()))
    summary.update(
        checkpoint=args.checkpoint.name, split=args.split, scoring=args.scoring,
        whatsapp=args.whatsapp, n_clips=len(rows), rejected_by_reason=rejected,
        sampled=bool(args.max_clips), seconds=round(time.monotonic() - started),
    )  # fmt: skip
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.with_suffix(".json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    with args.out.with_suffix(".csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, ["sample_id", "label", "generator", "score"])
        writer.writeheader()
        writer.writerows(rows)
    low, high = summary["ci95"]
    print(f"{args.split} {args.scoring}{' +whatsapp' if args.whatsapp else ''}: "
          f"EER {summary['eer']:.2%} (95% interval {low:.2%} to {high:.2%}), "
          f"{summary['n_spoof']} spoof, {summary['n_bonafide']} bona fide, "
          f"{summary['n_rejected']} not scored")  # fmt: skip


if __name__ == "__main__":
    main()
