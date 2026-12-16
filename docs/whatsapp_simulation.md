# WhatsApp compression simulation

Code: `ml/common/whatsapp_sim.py` (specification section 13.5). WhatsApp does not publish its
settings, so these values **approximate** what it does. They are the values the specification
gives; nothing here was measured from real WhatsApp files. The real-channel subset (voice notes
actually sent between two phones) is what tests how close the simulation is.

| Media | Output | Values |
|---|---|---|
| Image | `.jpg` | Long side shrunk to 1600 px (never enlarged), JPEG quality 60 to 75, all metadata removed |
| Voice note | `.ogg` | Opus, mono, 16 kHz, 16 to 24 kbps, metadata removed |
| Video | `.mp4` | H.264, long side shrunk to 848 px (never enlarged), CRF 28 to 32, AAC 64 kbps, metadata removed |

Inside each range the value is picked with `random.Random(seed)`, so the same file and seed always
give the same output (default seed 42). "Forwarded twice" (`twice=True`) runs the simulation two
times in a row, each with its own settings from the same random stream.

```python
from pathlib import Path
from ml.common.whatsapp_sim import simulate

simulate(Path("voice.wav"), Path("out/voice"), "audio")              # out/voice.ogg
simulate(Path("photo.png"), Path("out/photo"), "image", twice=True)  # out/photo.jpg
```

Needs `ffmpeg` with libopus and libx264 (the backend image has them).
