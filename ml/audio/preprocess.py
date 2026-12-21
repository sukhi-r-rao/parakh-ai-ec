"""Audio preprocessing (specification section 8.1).

Decode to mono 16 kHz 16-bit PCM, reject unusable clips, trim silence, peak-normalise to
-1 dBFS, cut into 4-second windows with 2-second overlap, and record warnings.
The same function is used for training data and for uploads.
"""

import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

SAMPLE_RATE = 16000
MIN_SECONDS = 1.0
MAX_SECONDS = 300.0
SHORT_SECONDS = 3.0
MAX_SILENCE_SHARE = 0.90
WINDOW_SECONDS = 4.0
HOP_SECONDS = 2.0
PEAK_DBFS = -1.0
CLIPPING_SHARE = 0.001
LOW_SNR_DB = 10.0
LOW_BITRATE_BPS = 32_000
# Energy-based voice activity detection: 25 ms frames, a frame is silent when it is
# more than 35 dB below the loudest frame (and never above an absolute floor).
FRAME = 400
SILENCE_BELOW_PEAK_DB = 35.0
DECODE_TIMEOUT_SECONDS = 120

Audio = NDArray[np.float32]


class AudioRejected(ValueError):
    """The clip cannot be analysed. The message is safe to show to the user."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass
class Window:
    start_s: float
    end_s: float
    samples: Audio
    padded: bool  # the last window is padded with zeros


@dataclass
class Prepared:
    audio: Audio  # trimmed, peak-normalised, in [-1, 1]
    duration_s: float
    windows: list[Window]
    warnings: list[str] = field(default_factory=list)
    offset_s: float = 0.0  # silence trimmed from the start of the original


def decode(data: bytes) -> Audio:
    """Any format FFmpeg reads, as mono 16 kHz float samples.

    The bytes go through a temporary file: phone recordings (.m4a, .mp4) often keep their
    index at the end of the file, which FFmpeg cannot reach when reading from a pipe.
    """
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder) / "input"
        source.write_bytes(data)
        try:
            result = subprocess.run(
                ["ffmpeg", "-nostdin", "-v", "error", "-protocol_whitelist", "file,pipe",
                 "-i", str(source), "-vn", "-ac", "1", "-ar", str(SAMPLE_RATE),
                 "-f", "s16le", "pipe:1"],
                capture_output=True,
                timeout=DECODE_TIMEOUT_SECONDS,
                check=False,
            )  # fmt: skip
        except subprocess.TimeoutExpired as error:
            raise AudioRejected("decode_failed", "The audio took too long to read.") from error
    if result.returncode or not result.stdout:
        raise AudioRejected("decode_failed", "The audio could not be read.")
    pcm = np.frombuffer(result.stdout[: len(result.stdout) // 2 * 2], dtype="<i2")
    return (pcm.astype(np.float32) / 32768.0).astype(np.float32)


def _frame_db(audio: Audio) -> NDArray[np.float64]:
    count = len(audio) // FRAME
    frames = audio[: count * FRAME].reshape(count, FRAME).astype(np.float64)
    return 10 * np.log10(np.mean(frames**2, axis=1) + 1e-10)


def voiced_frames(audio: Audio) -> NDArray[np.bool_]:
    """True for frames that are not silence."""
    levels = _frame_db(audio)
    if levels.size == 0:
        return np.zeros(0, dtype=bool)
    return levels > max(levels.max() - SILENCE_BELOW_PEAK_DB, -70.0)


def estimate_snr_db(audio: Audio) -> float | None:
    """Loud frames against the quietest frames, in dB. None if the clip has no quiet part."""
    levels = np.sort(_frame_db(audio))
    if levels.size < 10:
        return None
    tenth = max(1, levels.size // 10)
    return float(np.mean(levels[-tenth * 3 :]) - np.mean(levels[:tenth]))


def peak_normalise(audio: Audio) -> Audio:
    peak = float(np.max(np.abs(audio))) if audio.size else 0.0
    if peak == 0.0:
        return audio
    return (audio * (10 ** (PEAK_DBFS / 20) / peak)).astype(np.float32)


def split_windows(audio: Audio) -> list[Window]:
    size, hop = int(WINDOW_SECONDS * SAMPLE_RATE), int(HOP_SECONDS * SAMPLE_RATE)
    windows = []
    start = 0
    while True:
        chunk = audio[start : start + size]
        padded = len(chunk) < size
        if padded:
            chunk = np.pad(chunk, (0, size - len(chunk)))
        windows.append(
            Window(start / SAMPLE_RATE, min(start + size, len(audio)) / SAMPLE_RATE, chunk, padded)
        )
        if start + size >= len(audio):
            return windows
        start += hop


def prepare(audio: Audio, bitrate_bps: int | None = None) -> Prepared:
    """Run steps 2 to 5 of section 8.1 on decoded audio.

    ``bitrate_bps`` is the bitrate of the original file when its container reports one.
    """
    duration = len(audio) / SAMPLE_RATE
    if duration < MIN_SECONDS:
        raise AudioRejected("too_short", "The audio is shorter than 1 second.")
    if duration > MAX_SECONDS:
        raise AudioRejected("too_long", "The audio is longer than 5 minutes.")

    warnings = []
    clipped = float(np.mean(np.abs(audio) >= 0.999))
    if clipped > CLIPPING_SHARE:
        warnings.append("clipping")
    snr = estimate_snr_db(audio)
    if snr is not None and snr < LOW_SNR_DB:
        warnings.append("low_snr")
    if bitrate_bps is not None and bitrate_bps < LOW_BITRATE_BPS:
        warnings.append("heavy_compression")

    voiced = voiced_frames(audio)
    if voiced.size == 0 or not voiced.any() or 1 - voiced.mean() > MAX_SILENCE_SHARE:
        raise AudioRejected("mostly_silence", "The audio is almost all silence.")
    positions = np.flatnonzero(voiced)
    trimmed = audio[positions[0] * FRAME : (positions[-1] + 1) * FRAME]
    if len(trimmed) / SAMPLE_RATE < MIN_SECONDS:
        raise AudioRejected("too_short", "Less than 1 second of speech was found.")
    if len(trimmed) / SAMPLE_RATE < SHORT_SECONDS:
        warnings.append("very_short")

    normalised = peak_normalise(trimmed)
    offset = positions[0] * FRAME / SAMPLE_RATE
    return Prepared(
        normalised, len(normalised) / SAMPLE_RATE, split_windows(normalised), warnings, offset
    )
