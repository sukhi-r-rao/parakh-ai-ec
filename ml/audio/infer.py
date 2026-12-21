"""Run the trained SSL-AASIST checkpoint. Imports PyTorch, so only the model worker uses it."""

from collections.abc import Callable
from pathlib import Path

import numpy as np
import torch
from numpy.typing import NDArray

from ml.audio.ssl_aasist import XLSR_300M, Model, SSLModel

Scorer = Callable[[NDArray[np.float32]], list[float]]


def load_scorer(checkpoint: Path, frontend: str = XLSR_300M, batch: int = 4) -> Scorer:
    """A function from windows (count, 64000) to the spoof probability of each window."""
    # The front end's settings sit beside the checkpoint, so no outside request is made.
    local = checkpoint.parent / "xlsr-300m"
    model = Model(SSLModel(str(local) if local.is_dir() else frontend, pretrained=False))
    state = torch.load(checkpoint, map_location="cpu", weights_only=True)
    model.load_state_dict(state.get("model", state))
    model.eval()

    def score(windows: NDArray[np.float32]) -> list[float]:
        scores: list[float] = []
        with torch.no_grad():
            for start in range(0, len(windows), batch):
                logits = model(torch.from_numpy(windows[start : start + batch]))
                scores.extend(torch.softmax(logits, dim=1)[:, 1].tolist())
        return scores

    return score
