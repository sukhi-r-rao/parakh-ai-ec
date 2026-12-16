"""Log-mel spectrogram image for the result page (specification section 8.3)."""

import io

import numpy as np
from numpy.typing import NDArray
from PIL import Image

from ml.audio.preprocess import SAMPLE_RATE, Audio

N_MELS = 80
N_FFT = 1024
HOP = 160  # 10 ms
WIN = 400  # 25 ms
MAX_WIDTH = 1200  # pixels
FLOOR_DB = -80.0
# Dark to bright, for the picture only.
_STOPS = np.array(
    [[8, 10, 30], [60, 30, 110], [150, 50, 110], [230, 110, 60], [250, 220, 120]], dtype=np.float64
)


def _hz_to_mel(hz: float | NDArray[np.float64]) -> float | NDArray[np.float64]:
    return 2595.0 * np.log10(1.0 + np.asarray(hz) / 700.0)


def _mel_to_hz(mel: NDArray[np.float64]) -> NDArray[np.float64]:
    return 700.0 * (10.0 ** (mel / 2595.0) - 1.0)


def mel_filterbank(n_mels: int = N_MELS) -> NDArray[np.float64]:
    """Triangular filters on the FFT bin frequencies, shape (n_mels, N_FFT // 2 + 1)."""
    points = _mel_to_hz(np.linspace(_hz_to_mel(0.0), _hz_to_mel(SAMPLE_RATE / 2), n_mels + 2))
    bins = np.linspace(0.0, SAMPLE_RATE / 2, N_FFT // 2 + 1)
    ramps = points[:, None] - bins[None, :]
    rising = -ramps[:-2] / np.diff(points)[:-1, None]
    falling = ramps[2:] / np.diff(points)[1:, None]
    return np.maximum(0.0, np.minimum(rising, falling))


def log_mel(audio: Audio) -> NDArray[np.float64]:
    """Decibels relative to the loudest cell, shape (N_MELS, frames), from -80 to 0."""
    padded = np.pad(audio.astype(np.float64), (N_FFT // 2, N_FFT // 2), mode="reflect")
    count = 1 + (len(padded) - WIN) // HOP
    index = np.arange(WIN)[None, :] + HOP * np.arange(count)[:, None]
    frames = padded[index] * np.hanning(WIN)
    power = np.abs(np.fft.rfft(frames, n=N_FFT, axis=1)) ** 2
    mel = mel_filterbank() @ power.T
    db = 10.0 * np.log10(mel + 1e-10)
    return np.maximum(db - db.max(), FLOOR_DB)


def spectrogram_png(audio: Audio, height: int = 240) -> bytes:
    """The log-mel as a PNG: time to the right, low frequencies at the bottom."""
    grid = (log_mel(audio) - FLOOR_DB) / -FLOOR_DB  # 0 to 1
    position = grid * (len(_STOPS) - 1)
    low = np.clip(np.floor(position).astype(int), 0, len(_STOPS) - 2)
    share = (position - low)[..., None]
    colours = _STOPS[low] * (1 - share) + _STOPS[low + 1] * share
    picture = Image.fromarray(np.flipud(colours).astype(np.uint8), "RGB")
    picture = picture.resize((min(picture.width, MAX_WIDTH), height), Image.Resampling.BILINEAR)
    out = io.BytesIO()
    picture.save(out, "PNG", optimize=True)
    return out.getvalue()
