"""Upload limits, loaded from limits.yaml."""

from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import BaseModel


class FileLimits(BaseModel):
    extensions: list[str]
    max_bytes: int


class TextLimits(FileLimits):
    min_words: int
    max_words: int


class ImageLimits(FileLimits):
    min_side: int
    max_side: int


class AudioLimits(FileLimits):
    min_seconds: float
    max_seconds: float


class VideoLimits(AudioLimits):
    max_long_side: int
    max_short_side: int


class Limits(BaseModel):
    text: TextLimits
    image: ImageLimits
    audio: AudioLimits
    reference: AudioLimits
    video: VideoLimits


@lru_cache
def get_limits() -> Limits:
    path = Path(__file__).with_name("limits.yaml")
    return Limits.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
