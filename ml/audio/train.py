"""Fine-tune SSL-AASIST on a manifest (specification section 8.2). Run on Kaggle or Colab.

    python -m ml.audio.train --manifest datasets/asvspoof2019_la/manifest.csv \
        --root /kaggle/working/LA_unzipped --out /kaggle/working/run1 --epochs 5

A checkpoint is written after every epoch (`last.pt`) and when validation EER improves
(`best.pt`); `--resume` continues from `last.pt` after a cut-off session. Validation uses
only the validation split. The test split is never read here (specification section 7).
"""

import argparse
import json
import random
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from torch import nn
from torch.utils.data import DataLoader, Dataset

from ml.audio.augment import augment
from ml.audio.metrics import eer
from ml.audio.ssl_aasist import WINDOW_SAMPLES, Model, SSLModel
from ml.common.data.manifest import Sample, read_manifest

SEED = 42
SPOOF = 1  # class index; bona fide is 0


def load(path: Path) -> np.ndarray:
    audio, rate = sf.read(path, dtype="float32", always_2d=False)
    if rate != 16000:
        raise ValueError(f"{path}: expected 16 kHz, got {rate}")
    return audio


def crop(audio: np.ndarray, rng: random.Random | None) -> np.ndarray:
    """Exactly WINDOW_SAMPLES: a random crop for training, the start for evaluation.

    Short clips are repeated to fill the window.
    """
    if len(audio) < WINDOW_SAMPLES:
        audio = np.tile(audio, WINDOW_SAMPLES // len(audio) + 1)
    start = rng.randrange(len(audio) - WINDOW_SAMPLES + 1) if rng else 0
    return audio[start : start + WINDOW_SAMPLES]


class Clips(Dataset):  # type: ignore[type-arg]
    def __init__(self, samples: list[Sample], root: Path, training: bool, augmenting: bool = True):
        self.samples, self.root, self.training = samples, root, training
        self.augmenting = augmenting

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, index: int) -> tuple[torch.Tensor, int]:
        sample = self.samples[index]
        rng = (
            random.Random(SEED + index + int(time.time_ns() % 1_000_000)) if self.training else None
        )
        audio = crop(load(self.root / sample.path), rng)
        if rng and self.augmenting:
            audio = augment(audio, rng)
        return torch.from_numpy(audio), int(sample.label == "spoof")


def evaluate(model: nn.Module, loader: DataLoader, device: str) -> dict[str, float]:  # type: ignore[type-arg]
    model.eval()
    spoof, bonafide = [], []
    with torch.no_grad():
        for audio, labels in loader:
            logits = model(audio.to(device))
            scores = torch.softmax(logits.float(), dim=1)[:, SPOOF].cpu().numpy()
            for score, label in zip(scores, labels.numpy(), strict=True):
                (spoof if label == SPOOF else bonafide).append(float(score))
    rate, threshold = eer(spoof, bonafide)
    return {"eer": rate, "threshold": threshold, "n_spoof": len(spoof), "n_bonafide": len(bonafide)}


def class_weights(samples: list[Sample]) -> torch.Tensor:
    """Inverse-frequency weights, so the 10% bona fide class is not ignored."""
    spoof = sum(s.label == "spoof" for s in samples)
    counts = torch.tensor([len(samples) - spoof, spoof], dtype=torch.float32)
    return len(samples) / (2 * counts)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument(
        "--root", type=Path, required=True, help="manifest paths are relative to this"
    )
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument(
        "--lr", type=float, default=1e-5, help="learning rate of the XLS-R front end"
    )
    parser.add_argument(
        "--lr-head", type=float, default=1e-4, help="learning rate of the AASIST back end"
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument(
        "--no-augment", action="store_true", help="for diagnosis: train on clean audio"
    )
    parser.add_argument("--max-train", type=int, help="use only this many training clips")
    parser.add_argument("--max-val", type=int, help="use only this many validation clips")
    parser.add_argument("--frontend", default=None, help="Hugging Face name; default XLS-R 300M")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--max-hours",
        type=float,
        help="stop training after this long, then validate and save, so a session cut-off "
        "(Kaggle ends one at about 12 hours) cannot lose the run",
    )
    args = parser.parse_args()

    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    args.out.mkdir(parents=True, exist_ok=True)

    samples = read_manifest(args.manifest)
    chooser = random.Random(SEED)
    train = [s for s in samples if s.split == "train"]
    val = [s for s in samples if s.split == "val"]
    if args.max_train:
        train = chooser.sample(train, min(args.max_train, len(train)))
    if args.max_val:
        val = chooser.sample(val, min(args.max_val, len(val)))

    model = Model(SSLModel(args.frontend) if args.frontend else None).to(device)
    front = list(model.ssl_model.parameters())
    front_ids = {id(p) for p in front}
    head = [p for p in model.parameters() if id(p) not in front_ids]
    optimiser = torch.optim.Adam(
        [{"params": front, "lr": args.lr}, {"params": head, "lr": args.lr_head}], weight_decay=1e-4
    )
    loss_fn = nn.CrossEntropyLoss(weight=class_weights(train).to(device))
    scaler = torch.amp.GradScaler(enabled=device == "cuda")

    history: list[dict[str, float]] = []
    start_epoch, best = 0, float("inf")
    last = args.out / "last.pt"
    if args.resume and last.exists():
        state = torch.load(last, map_location=device)
        model.load_state_dict(state["model"])
        optimiser.load_state_dict(state["optimiser"])
        history, start_epoch, best = state["history"], state["epoch"], state["best"]
        print(f"Resumed after epoch {start_epoch}")

    loader = DataLoader(
        Clips(train, args.root, True, not args.no_augment),
        args.batch_size,
        shuffle=True,
        num_workers=args.workers,
        drop_last=True,
    )
    val_loader = DataLoader(Clips(val, args.root, False), args.batch_size, num_workers=args.workers)

    started = time.monotonic()
    out_of_time = False
    for epoch in range(start_epoch, args.epochs):
        model.train()
        total, count, skipped = 0.0, 0, 0
        for audio, labels in loader:
            audio, labels = audio.to(device), labels.to(device)
            optimiser.zero_grad(set_to_none=True)
            with torch.autocast(device_type=device, dtype=torch.float16, enabled=device == "cuda"):
                loss = loss_fn(model(audio).float(), labels)
            scaler.scale(loss).backward()
            scale_before = scaler.get_scale()
            scaler.step(optimiser)
            scaler.update()
            skipped += scaler.get_scale() < scale_before  # fp16 overflow: the step was dropped
            total, count = total + float(loss), count + 1
            if count % 100 == 0:
                spent = (time.monotonic() - started) / 60
                print(
                    f"epoch {epoch + 1} step {count} loss {total / count:.4f} "
                    f"({spent:.1f} min, {skipped} steps skipped)",
                    flush=True,
                )
            if args.max_hours and time.monotonic() - started > args.max_hours * 3600:
                out_of_time = True
                print("Time budget reached: validating and saving.", flush=True)
                break
        result = {"epoch": epoch + 1, "train_loss": total / max(count, 1)}
        result.update(evaluate(model, val_loader, device))
        history.append(result)
        print(json.dumps(result), flush=True)
        if result["eer"] < best:
            best = result["eer"]
            torch.save(model.state_dict(), args.out / "best.pt")
        torch.save({"model": model.state_dict(), "optimiser": optimiser.state_dict(),
                    "history": history, "epoch": epoch + 1, "best": best}, last)  # fmt: skip
        (args.out / "history.json").write_text(json.dumps(history, indent=2), encoding="utf-8")
        if out_of_time:
            break


if __name__ == "__main__":
    main()
