"""WhatsApp compression simulation (specification section 13.5).

WhatsApp does not publish its settings. These values approximate what it does and are
written down here and in docs/whatsapp_simulation.md so every reported number can be
reproduced. The same seed always gives the same settings.

    image       long side at most 1600 px, JPEG quality 60 to 75, metadata removed
    voice note  Opus in .ogg, mono, 16 kHz, 16 to 24 kbps
    video       H.264, long side at most 848 px, CRF 28 to 32, AAC audio at 64 kbps

"Forwarded twice" runs the simulation two times, each time with its own settings.
"""

import random
import subprocess
from pathlib import Path

from PIL import Image

IMAGE_LONG_SIDE = 1600
JPEG_QUALITY = (60, 75)
AUDIO_SAMPLE_RATE = 16000
OPUS_KBPS = (16, 24)
VIDEO_LONG_SIDE = 848
VIDEO_CRF = (28, 32)
VIDEO_AUDIO_KBPS = 64
EXTENSIONS = {"image": ".jpg", "audio": ".ogg", "video": ".mp4"}
TIMEOUT_SECONDS = 600


def _run(command: list[str]) -> None:
    result = subprocess.run(
        command, capture_output=True, text=True, timeout=TIMEOUT_SECONDS, check=False
    )
    if result.returncode:
        raise RuntimeError(f"{command[0]} failed: {result.stderr.strip()[-300:]}")


def simulate_image(source: Path, target: Path, rng: random.Random) -> None:
    with Image.open(source) as image:
        picture = image.convert("RGB")  # a new image: the metadata is not carried over
    scale = IMAGE_LONG_SIDE / max(picture.size)
    if scale < 1:
        size = (max(1, round(picture.width * scale)), max(1, round(picture.height * scale)))
        picture = picture.resize(size, Image.Resampling.LANCZOS)
    picture.save(target, "JPEG", quality=rng.randint(*JPEG_QUALITY))


def simulate_audio(source: Path, target: Path, rng: random.Random) -> None:
    _run(
        [
            "ffmpeg", "-nostdin", "-y", "-v", "error", "-i", str(source),
            "-vn", "-map_metadata", "-1",
            "-ac", "1", "-ar", str(AUDIO_SAMPLE_RATE),
            "-c:a", "libopus", "-b:a", f"{rng.randint(*OPUS_KBPS)}k",
            "-f", "ogg", str(target),
        ]
    )  # fmt: skip


def simulate_video(source: Path, target: Path, rng: random.Random) -> None:
    side = VIDEO_LONG_SIDE
    # Shrink the long side to the limit. A smaller video is not enlarged.
    scale = f"scale=w='if(gt(iw,ih),min({side},iw),-2)':h='if(gt(iw,ih),-2,min({side},ih))'"
    _run(
        [
            "ffmpeg", "-nostdin", "-y", "-v", "error", "-i", str(source),
            "-map_metadata", "-1", "-vf", scale,
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(rng.randint(*VIDEO_CRF)),
            "-c:a", "aac", "-b:a", f"{VIDEO_AUDIO_KBPS}k",
            "-movflags", "+faststart", str(target),
        ]
    )  # fmt: skip


_SIMULATORS = {"image": simulate_image, "audio": simulate_audio, "video": simulate_video}


def simulate(
    source: Path,
    target: Path,
    modality: str,
    twice: bool = False,
    seed: int = 42,
) -> Path:
    """Write the compressed copy of `source` to `target` (its suffix is replaced)."""
    if modality not in _SIMULATORS:
        raise ValueError(f"No WhatsApp simulation for {modality!r}")
    rng = random.Random(seed)
    target = target.with_suffix(EXTENSIONS[modality])
    target.parent.mkdir(parents=True, exist_ok=True)
    if not twice:
        _SIMULATORS[modality](source, target, rng)
        return target
    middle = target.with_name(target.stem + ".first" + target.suffix)
    try:
        _SIMULATORS[modality](source, middle, rng)
        _SIMULATORS[modality](middle, target, rng)
    finally:
        middle.unlink(missing_ok=True)
    return target
