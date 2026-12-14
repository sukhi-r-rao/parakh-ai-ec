"""Warning codes, each with the sentence shown to users."""

from enum import StrEnum


class WarningCode(StrEnum):
    MOCK_RESULT = "mock_result"
    HEAVY_COMPRESSION = "heavy_compression"
    CLIPPING = "clipping"
    LOW_SNR = "low_snr"
    VERY_SHORT = "very_short"
    LOW_RESOLUTION = "low_resolution"
    GRAYSCALE_CONVERTED = "grayscale_converted"
    NO_AUDIO_TRACK = "no_audio_track"
    NO_FACE = "no_face"


WARNING_MESSAGES: dict[WarningCode, str] = {
    WarningCode.MOCK_RESULT: (
        "Demonstration result: no model has analysed this file. Do not rely on it."
    ),
    WarningCode.HEAVY_COMPRESSION: "Heavy compression detected.",
    WarningCode.CLIPPING: "The audio is clipped (too loud in places).",
    WarningCode.LOW_SNR: "There is a lot of background noise.",
    WarningCode.VERY_SHORT: "The clip is very short.",
    WarningCode.LOW_RESOLUTION: "Low resolution.",
    WarningCode.GRAYSCALE_CONVERTED: "The image is grayscale.",
    WarningCode.NO_AUDIO_TRACK: "No audio track.",
    WarningCode.NO_FACE: "No face detected.",
}
