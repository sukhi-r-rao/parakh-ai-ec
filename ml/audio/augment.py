"""Training augmentation for the audio detector (specification section 8.2).

Codec round trips (Opus, MP3, AMR-NB), additive noise, room reverb, speed perturbation
0.9 to 1.1 and gain of plus or minus 6 dB. Two honest differences from the specification:
noise is generated (white or pink), because MUSAN is not downloaded, and reverb uses a
synthetic decaying-noise impulse response rather than recorded rooms.
"""

import random
import subprocess

import numpy as np

from ml.audio.preprocess import SAMPLE_RATE, Audio, AudioRejected, decode

# (ffmpeg encoder, container, bitrate choices in kbps, or None for a fixed rate)
CODECS = (
    ("libopus", "ogg", (16, 24, 32)),
    ("libmp3lame", "mp3", (64, 96, 128)),
    ("libopencore_amrnb", "amr", None),  # AMR-NB: 8 kHz, 12.2 kbps
)


def codec_roundtrip(audio: Audio, rng: random.Random) -> Audio:
    """Encode with a random codec and decode again. Returns the input if ffmpeg fails."""
    encoder, container, rates = rng.choice(CODECS)
    pcm = (np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes()
    command = [
        "ffmpeg", "-nostdin", "-v", "error",
        "-f", "s16le", "-ar", str(SAMPLE_RATE), "-ac", "1", "-i", "pipe:0",
        "-c:a", encoder,
    ]  # fmt: skip
    if rates:
        command += ["-b:a", f"{rng.choice(rates)}k"]
    else:
        command += ["-ar", "8000", "-b:a", "12.2k"]
    command += ["-f", container, "pipe:1"]
    try:
        encoded = subprocess.run(command, input=pcm, capture_output=True, timeout=60, check=False)
        if encoded.returncode or not encoded.stdout:
            return audio
        decoded = decode(encoded.stdout)
    except (OSError, subprocess.TimeoutExpired, AudioRejected):
        return audio
    return _fit(decoded, len(audio))


def _fit(audio: Audio, length: int) -> Audio:
    if len(audio) >= length:
        return audio[:length]
    return np.pad(audio, (0, length - len(audio)))


def gain(audio: Audio, rng: random.Random, max_db: float = 6.0) -> Audio:
    return (audio * 10 ** (rng.uniform(-max_db, max_db) / 20)).astype(np.float32)


def speed(audio: Audio, rng: random.Random, low: float = 0.9, high: float = 1.1) -> Audio:
    """Change speed (and pitch) by resampling, keeping the original length."""
    factor = rng.uniform(low, high)
    positions = np.arange(0, len(audio) - 1, factor)
    stretched = np.interp(positions, np.arange(len(audio)), audio).astype(np.float32)
    return _fit(stretched, len(audio))


def noise(audio: Audio, rng: random.Random, low_db: float = 5.0, high_db: float = 30.0) -> Audio:
    """Add white or pink noise at a random signal-to-noise ratio."""
    generator = np.random.default_rng(rng.getrandbits(32))
    hiss = generator.standard_normal(len(audio))
    if rng.random() < 0.5:  # pink: 1/f spectrum
        spectrum = np.fft.rfft(hiss)
        spectrum /= np.sqrt(np.maximum(np.arange(len(spectrum)), 1))
        hiss = np.fft.irfft(spectrum, n=len(audio))
    power = float(np.mean(audio.astype(np.float64) ** 2)) + 1e-12
    target = power / 10 ** (rng.uniform(low_db, high_db) / 10)
    hiss *= np.sqrt(target / (float(np.mean(hiss**2)) + 1e-12))
    return (audio + hiss).astype(np.float32)


def reverb(audio: Audio, rng: random.Random) -> Audio:
    """Convolve with a synthetic room: noise that dies away, 0.2 to 0.8 s long."""
    generator = np.random.default_rng(rng.getrandbits(32))
    length = int(rng.uniform(0.2, 0.8) * SAMPLE_RATE)
    decay = np.exp(-6.9 * np.arange(length) / length)  # 60 dB down at the end
    response = generator.standard_normal(length) * decay
    response[0] = 1.0  # keep the direct sound
    response = response / np.abs(response).sum() * 2
    # Convolution through the FFT: the same result as np.convolve, hundreds of times faster.
    size = 1 << (len(audio) + length - 2).bit_length()
    spectrum = np.fft.rfft(audio.astype(np.float64), size) * np.fft.rfft(response, size)
    return np.fft.irfft(spectrum, size)[: len(audio)].astype(np.float32)


def augment(audio: Audio, rng: random.Random, p: float = 0.5) -> Audio:
    """Each effect is applied on its own with probability `p`."""
    steps = (speed, gain, noise, reverb, codec_roundtrip)
    for step in steps:
        if rng.random() < p:
            audio = step(audio, rng)
    return np.clip(audio, -1.0, 1.0).astype(np.float32)
