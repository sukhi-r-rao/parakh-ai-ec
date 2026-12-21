"""Audio preprocessing, window scoring and the spectrogram image (specification section 8)."""

import io
import wave

import numpy as np
import pytest
from PIL import Image

from ml.audio.preprocess import (
    SAMPLE_RATE,
    AudioRejected,
    decode,
    estimate_snr_db,
    peak_normalise,
    prepare,
    split_windows,
    voiced_frames,
)
from ml.audio.scoring import clip_score, score_windows, top_windows
from ml.audio.spectrogram import N_MELS, log_mel, mel_filterbank, spectrogram_png


def tone(
    seconds: float, level: float = 0.5, hz: float = 220.0, rate: int = SAMPLE_RATE
) -> np.ndarray:
    t = np.arange(int(seconds * rate)) / rate
    return (level * np.sin(2 * np.pi * hz * t)).astype(np.float32)


def silence(seconds: float) -> np.ndarray:
    return np.zeros(int(seconds * SAMPLE_RATE), dtype=np.float32)


def wav_bytes(audio: np.ndarray, rate: int = SAMPLE_RATE, channels: int = 1) -> bytes:
    pcm = (np.clip(audio, -1, 1) * 32767).astype("<i2")
    if channels == 2:
        pcm = np.repeat(pcm, 2)
    out = io.BytesIO()
    with wave.open(out, "wb") as handle:
        handle.setnchannels(channels)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(pcm.tobytes())
    return out.getvalue()


def test_decode_converts_to_mono_16k() -> None:
    audio = decode(wav_bytes(tone(1.0, hz=440, rate=44100), rate=44100, channels=2))
    assert audio.dtype == np.float32
    assert abs(len(audio) - SAMPLE_RATE) < 200  # one second, give or take resampler padding
    assert 0.4 < float(np.max(audio)) < 0.6


def test_decode_refuses_garbage() -> None:
    with pytest.raises(AudioRejected) as error:
        decode(b"this is not audio at all")
    assert error.value.code == "decode_failed"


def test_clips_outside_the_length_limits_are_rejected() -> None:
    with pytest.raises(AudioRejected) as short:
        prepare(tone(0.5))
    assert short.value.code == "too_short"
    with pytest.raises(AudioRejected) as long:
        prepare(tone(301.0))
    assert long.value.code == "too_long"


def test_mostly_silent_clip_is_rejected() -> None:
    audio = np.concatenate([tone(1.0), silence(19.0)])
    with pytest.raises(AudioRejected) as error:
        prepare(audio)
    assert error.value.code == "mostly_silence"
    with pytest.raises(AudioRejected):
        prepare(silence(5.0))


def test_leading_and_trailing_silence_is_trimmed_and_peak_is_minus_one_db() -> None:
    audio = np.concatenate([silence(1.0), tone(4.0, level=0.2), silence(1.0)])
    result = prepare(audio)
    assert 3.9 < result.duration_s < 4.1
    assert abs(float(np.max(np.abs(result.audio))) - 10 ** (-1 / 20)) < 1e-3


def test_very_short_speech_gets_a_warning() -> None:
    assert "very_short" in prepare(tone(2.0)).warnings
    assert "very_short" not in prepare(tone(5.0)).warnings


def test_clipping_and_bitrate_warnings() -> None:
    loud = np.clip(tone(5.0, level=3.0), -1, 1)
    assert "clipping" in prepare(loud).warnings
    assert "clipping" not in prepare(tone(5.0)).warnings
    assert "heavy_compression" in prepare(tone(5.0), bitrate_bps=24_000).warnings
    assert "heavy_compression" not in prepare(tone(5.0), bitrate_bps=64_000).warnings


def test_noisy_clip_gets_the_low_snr_warning() -> None:
    noise = np.random.default_rng(1).normal(0, 0.1, 5 * SAMPLE_RATE).astype(np.float32)
    assert "low_snr" in prepare(np.clip(noise + tone(5.0, 0.15), -1, 1)).warnings
    quiet = np.concatenate([tone(4.0), silence(1.0)])
    assert estimate_snr_db(quiet) is not None and "low_snr" not in prepare(quiet).warnings


def test_windows_are_four_seconds_with_two_second_overlap() -> None:
    windows = split_windows(tone(9.0))
    assert [w.start_s for w in windows] == [0.0, 2.0, 4.0, 6.0]
    assert all(len(w.samples) == 4 * SAMPLE_RATE for w in windows)
    assert [w.padded for w in windows] == [False, False, False, True]
    assert windows[-1].end_s == pytest.approx(9.0)
    assert not windows[-1].samples[-1]  # padded with zeros


def test_a_clip_of_exactly_one_window_is_one_window() -> None:
    windows = split_windows(tone(4.0))
    assert len(windows) == 1 and not windows[0].padded


def test_peak_normalise_leaves_silence_alone() -> None:
    assert not peak_normalise(silence(1.0)).any()
    assert voiced_frames(silence(1.0)).sum() == 0


def test_clip_score_is_the_mean_of_the_top_thirty_percent() -> None:
    assert clip_score([0.9]) == 0.9
    assert clip_score([0.1, 0.2, 0.3, 0.9]) == pytest.approx(0.6)  # top 2 of 4 (ceil of 1.2)
    scores = [0.0] * 7 + [0.5, 0.6, 1.0]
    assert clip_score(scores) == pytest.approx((1.0 + 0.6 + 0.5) / 3)
    with pytest.raises(ValueError):
        clip_score([])


def test_top_windows_best_first_with_seconds() -> None:
    windows = split_windows(tone(11.0))
    scores = [0.2, 0.9, 0.9, 0.1, 0.5]
    best = top_windows(score_windows(windows, scores))
    assert [(w.start_s, w.score) for w in best] == [(2.0, 0.9), (4.0, 0.9), (8.0, 0.5)]
    with pytest.raises(ValueError):
        score_windows(windows, [0.1])


def test_mel_filters_cover_the_spectrum() -> None:
    bank = mel_filterbank()
    assert bank.shape == (N_MELS, 513)
    assert (bank.sum(axis=1) > 0).all() and bank.max() <= 1.0


def test_log_mel_has_80_bins_and_a_tone_lights_its_own_band() -> None:
    mel = log_mel(tone(2.0, hz=1000))
    assert mel.shape[0] == N_MELS and mel.max() == 0.0 and mel.min() >= -80.0
    loudest = int(np.argmax(mel.mean(axis=1)))
    low = int(np.argmax(log_mel(tone(2.0, hz=200)).mean(axis=1)))
    assert loudest > low


def test_spectrogram_png_is_a_picture_of_the_requested_height() -> None:
    data = spectrogram_png(tone(3.0), height=120)
    with Image.open(io.BytesIO(data)) as image:
        assert image.format == "PNG" and image.height == 120 and image.width > 100
    with Image.open(io.BytesIO(spectrogram_png(tone(60.0)))) as wide:
        assert wide.width <= 1200


def test_eer_of_perfect_and_random_scores() -> None:
    from ml.audio.metrics import eer

    assert eer([0.9, 0.8, 0.95], [0.1, 0.2, 0.05])[0] == 0.0
    rng = np.random.default_rng(0)
    same = eer(rng.random(4000), rng.random(4000))[0]
    assert 0.45 < same < 0.55
    assert eer([0.1, 0.2], [0.9, 0.8])[0] == 1.0  # scores reversed
    with pytest.raises(ValueError):
        eer([], [0.5])


def test_eer_known_value() -> None:
    from ml.audio.metrics import eer

    # One spoof (0.4) scores below one genuine clip (0.5): 1 of 4 each way.
    value, _ = eer([0.4, 0.6, 0.7, 0.9], [0.1, 0.2, 0.3, 0.5])
    assert value == pytest.approx(0.25)


def test_augmentations_keep_length_and_range() -> None:
    import random

    from ml.audio.augment import augment, codec_roundtrip, gain, noise, reverb, speed

    audio = tone(3.0, 0.3)
    rng = random.Random(3)
    for step in (gain, speed, noise, reverb, codec_roundtrip):
        out = step(audio, rng)
        assert out.dtype == np.float32 and len(out) == len(audio), step.__name__
        assert np.isfinite(out).all()
    for seed in range(8):
        out = augment(audio, random.Random(seed), p=1.0)
        assert len(out) == len(audio) and float(np.abs(out).max()) <= 1.0


def test_gain_stays_within_six_db_and_noise_hits_its_snr() -> None:
    import random

    from ml.audio.augment import gain, noise

    audio = tone(2.0, 0.3)
    for seed in range(20):
        ratio = float(np.abs(gain(audio, random.Random(seed))).max() / np.abs(audio).max())
        assert 10 ** (-6 / 20) - 1e-3 <= ratio <= 10 ** (6 / 20) + 1e-3
    noisy = noise(audio, random.Random(1), low_db=10.0, high_db=10.0)
    extra = noisy - audio
    snr = 10 * np.log10(np.mean(audio**2) / np.mean(extra**2))
    assert snr == pytest.approx(10.0, abs=0.5)


def test_codec_roundtrip_changes_the_audio_when_ffmpeg_can_encode() -> None:
    import random

    from ml.audio.augment import codec_roundtrip

    audio = tone(2.0, 0.3, hz=300)
    changed = any(
        not np.array_equal(codec_roundtrip(audio, random.Random(seed)), audio) for seed in range(6)
    )
    assert changed


def test_codec_roundtrip_returns_the_audio_when_ffmpeg_is_missing(monkeypatch) -> None:
    import random

    from ml.audio import augment

    def missing(*args: object, **kwargs: object) -> None:
        raise FileNotFoundError("ffmpeg")

    monkeypatch.setattr(augment.subprocess, "run", missing)
    audio = tone(1.0)
    assert augment.codec_roundtrip(audio, random.Random(0)) is audio


def test_fft_reverb_equals_direct_convolution() -> None:
    import random

    from ml.audio.augment import reverb

    audio = tone(1.0, 0.3, hz=500)
    rng_a, rng_b = random.Random(5), random.Random(5)
    fast = reverb(audio, rng_a)
    # Rebuild the same room and convolve the slow way.
    generator = np.random.default_rng(rng_b.getrandbits(32))
    length = int(rng_b.uniform(0.2, 0.8) * SAMPLE_RATE)
    response = generator.standard_normal(length) * np.exp(-6.9 * np.arange(length) / length)
    response[0] = 1.0
    slow = np.convolve(audio.astype(np.float64), response / np.abs(response).sum() * 2)[
        : len(audio)
    ]
    assert np.allclose(fast, slow, atol=1e-5)
