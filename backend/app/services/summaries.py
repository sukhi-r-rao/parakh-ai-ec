"""Short summaries built only from result fields (no language model).

Stage 8 replaces this with the Jinja2 templates of section 14.
"""

from app.schemas.result import DetectorResult
from ml.common.decision.labels import Label

PARTS = {
    "video_face": "the video",
    "video_frames": "the video frames",
    "audio_spoof": "the audio",
    "image": "the image",
    "text": "the text",
}


def summarise(findings: list[DetectorResult], disagreement: bool) -> str:
    detected = [f for f in findings if f.label == Label.INDICATORS_DETECTED]
    if detected:
        where = " and ".join(PARTS[f.detector] for f in detected)
        sentence = f"Indicators of AI generation or manipulation were found in {where}."
        return f"{sentence} The findings disagree." if disagreement else sentence
    if all(f.label == Label.NO_STRONG_INDICATORS for f in findings):
        return "No strong indicators were found. This does not show the content is untouched."
    return "There is not enough evidence to give a result."
