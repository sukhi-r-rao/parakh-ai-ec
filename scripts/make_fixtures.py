"""Regenerate tests/fixtures: small synthetic files, free of any licence or personal data.

Needs FFmpeg, so run it in the test container:
    docker compose run --rm tests python scripts/make_fixtures.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

import media  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures"


def main() -> None:
    FIXTURES.mkdir(exist_ok=True)
    media.image(FIXTURES / "image.png", size=(320, 240))
    media.image(FIXTURES / "image.jpg", size=(320, 240))
    media.audio(FIXTURES / "voice-note.opus", seconds=8)
    media.audio(FIXTURES / "reference.wav", seconds=6)
    media.video(FIXTURES / "clip.mp4", seconds=4)
    # WebM plays in every Chromium build, including the one used by the browser tests.
    media.video(FIXTURES / "clip.webm", seconds=4)
    (FIXTURES / "not-an-image.jpg").write_bytes(b"MZ" + bytes(300))
    (FIXTURES / "message.txt").write_text(media.words(60) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
