"""Upload validation through the API (specification sections 19 and 21)."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

import media
from app.limits import get_limits

pytestmark = pytest.mark.skipif(not media.has_decoders(), reason="needs FFmpeg and libmagic")


def upload(client: TestClient, route: str, path: Path, name: str | None = None):
    with path.open("rb") as handle:
        return client.post(f"/api/v1/analyze/{route}", files={"file": (name or path.name, handle)})


def code_of(response) -> str:
    return response.json()["error"]["code"]


def nothing_stored(client: TestClient, storage) -> bool:
    return storage.objects == {}


@pytest.mark.parametrize("extension", ["jpg", "jpeg", "png", "webp"])
def test_upload_valid_image(client: TestClient, tmp_path: Path, extension: str) -> None:
    response = upload(client, "image", media.image(tmp_path / f"a.{extension}"))
    assert response.status_code == 200, response.text
    assert response.json()["result"]["status"] == "complete"


@pytest.mark.parametrize("extension", ["wav", "mp3", "m4a", "ogg", "opus"])
def test_upload_valid_audio(client: TestClient, tmp_path: Path, extension: str) -> None:
    response = upload(client, "audio", media.audio(tmp_path / f"a.{extension}"))
    assert response.status_code == 202, response.text


@pytest.mark.parametrize("extension", ["mp4", "mov", "webm"])
def test_upload_valid_video(client: TestClient, tmp_path: Path, extension: str) -> None:
    response = upload(client, "video", media.video(tmp_path / f"a.{extension}"))
    assert response.status_code == 202, response.text


@pytest.mark.parametrize("extension", ["txt", "pdf", "docx"])
def test_upload_valid_text_file(client: TestClient, tmp_path: Path, extension: str) -> None:
    path = tmp_path / f"a.{extension}"
    text = media.words(60)
    if extension == "txt":
        path.write_text(text)
    elif extension == "pdf":
        media.pdf_file(path, text)
    else:
        media.docx_file(path, text)
    response = upload(client, "text", path)
    assert response.status_code == 200, response.text


def test_upload_wrong_extension(client: TestClient, tmp_path: Path, storage) -> None:
    path = tmp_path / "tool.exe"
    path.write_bytes(b"MZ" + b"\0" * 100)
    response = upload(client, "image", path)
    assert (response.status_code, code_of(response)) == (415, "UNSUPPORTED_FORMAT")
    assert nothing_stored(client, storage)


@pytest.mark.parametrize("route, name", [("image", "a.jpg"), ("audio", "a.mp3")])
def test_upload_mime_mismatch(
    client: TestClient, tmp_path: Path, storage, route: str, name: str
) -> None:
    path = tmp_path / name
    path.write_bytes(b"MZ\x90\x00\x03\x00\x00\x00\x04\x00\x00\x00\xff\xff" + b"\0" * 200)
    response = upload(client, route, path)
    assert (response.status_code, code_of(response)) == (415, "MIME_MISMATCH")
    assert nothing_stored(client, storage)


def test_upload_mime_mismatch_between_image_types(client: TestClient, tmp_path: Path) -> None:
    png = media.image(tmp_path / "a.png")
    response = upload(client, "image", png, "a.jpg")
    assert code_of(response) == "MIME_MISMATCH"


@pytest.mark.parametrize("route, name", [("image", "a.jpg"), ("audio", "a.wav")])
def test_upload_empty_file(client: TestClient, tmp_path: Path, route: str, name: str) -> None:
    path = tmp_path / name
    path.touch()
    response = upload(client, route, path)
    assert (response.status_code, code_of(response)) == (400, "INVALID_INPUT")


@pytest.mark.parametrize(
    "route, name",
    [
        ("image", "a.jpg"),
        ("image", "a.png"),
        ("audio", "a.wav"),
        ("audio", "a.m4a"),
        ("video", "a.mp4"),
        ("video", "a.webm"),
        ("text", "a.pdf"),
        ("text", "a.docx"),
    ],
)
def test_upload_truncated_file(
    client: TestClient, tmp_path: Path, storage, route: str, name: str
) -> None:
    path = tmp_path / name
    suffix = path.suffix[1:]
    if route == "image":
        Image.effect_noise((256, 256), 80).save(path)
    elif route == "audio":
        media.audio(path)
    elif route == "video":
        media.video(path)
    elif suffix == "pdf":
        media.pdf_file(path, media.words(60))
    else:
        media.docx_file(path, media.words(60))
    data = path.read_bytes()
    path.write_bytes(data[: len(data) // 2])
    response = upload(client, route, path)
    assert response.status_code in (400, 415), response.text
    assert code_of(response) in ("CORRUPT_FILE", "MIME_MISMATCH")
    assert nothing_stored(client, storage)


@pytest.mark.parametrize("route, name", [("image", "a.jpg"), ("audio", "a.wav")])
def test_upload_oversized_file(client: TestClient, tmp_path: Path, route: str, name: str) -> None:
    limit = get_limits().image if route == "image" else get_limits().audio
    path = tmp_path / name
    with path.open("wb") as handle:
        handle.truncate(limit.max_bytes + 1)
    response = upload(client, route, path)
    assert (response.status_code, code_of(response)) == (413, "FILE_TOO_LARGE")
    assert response.json()["error"]["details"]["max_bytes"] == limit.max_bytes


@pytest.mark.parametrize("name", ["../../etc/passwd", "..\\..\\boot.png", "nul\x00.png"])
def test_upload_filename_with_path_or_control_characters(
    client: TestClient, tmp_path: Path, storage, name: str
) -> None:
    path = media.image(tmp_path / "a.png")
    response = upload(client, "image", path, name)
    # Some names are escaped in transit; either way no path may reach storage.
    if response.status_code == 200:
        assert all(".." not in key and "\x00" not in key for key in storage.objects)
    else:
        assert code_of(response) in ("INVALID_INPUT", "UNSUPPORTED_FORMAT")


def test_upload_10000_character_filename_is_refused(
    client: TestClient, tmp_path: Path, storage
) -> None:
    # The multipart parser refuses the oversized header before our code runs.
    path = media.image(tmp_path / "a.png")
    response = upload(client, "image", path, "a" * 10_000 + ".png")
    assert (response.status_code, code_of(response)) == (400, "INVALID_INPUT")
    assert nothing_stored(client, storage)


def test_upload_long_filename_is_shortened(client: TestClient, tmp_path: Path, storage) -> None:
    path = media.image(tmp_path / "a.png")
    response = upload(client, "image", path, "a" * 500 + ".png")
    assert response.status_code == 200, response.text
    shown = response.json()["result"]["input"]["filename_display"]
    assert len(shown) == 100 and shown.endswith(".png")
    assert all(len(key) < 100 for key in storage.objects)


def test_upload_voice_check_valid(client: TestClient, tmp_path: Path) -> None:
    reference = media.audio(tmp_path / "ref.wav", seconds=6)
    suspicious = media.audio(tmp_path / "sus.opus")
    with reference.open("rb") as first, suspicious.open("rb") as second:
        response = client.post(
            "/api/v1/analyze/voice-check",
            files={"reference": ("ref.wav", first), "suspicious": ("sus.opus", second)},
        )
    assert response.status_code == 202, response.text


def test_voice_check_reference_too_short(client: TestClient, tmp_path: Path, storage) -> None:
    clip = media.audio(tmp_path / "short.wav", seconds=3)
    with clip.open("rb") as first, clip.open("rb") as second:
        response = client.post(
            "/api/v1/analyze/voice-check",
            files={"reference": ("a.wav", first), "suspicious": ("b.wav", second)},
        )
    assert code_of(response) == "DURATION_OUT_OF_RANGE"
    assert nothing_stored(client, storage)


@pytest.mark.parametrize("mode, name", [("RGB", "a.png"), ("RGBA", "a.png"), ("CMYK", "a.jpg")])
def test_image_colour_modes(client: TestClient, tmp_path: Path, mode: str, name: str) -> None:
    assert upload(client, "image", media.image(tmp_path / name, mode=mode)).status_code == 200


def test_image_grayscale_adds_warning(client: TestClient, tmp_path: Path) -> None:
    response = upload(client, "image", media.image(tmp_path / "a.png", mode="L"))
    assert "grayscale_converted" in response.json()["result"]["warning_messages"]


@pytest.mark.parametrize("size", [(1, 1), (63, 200), (8001, 64)])
def test_image_outside_size_limits(
    client: TestClient, tmp_path: Path, size: tuple[int, int]
) -> None:
    response = upload(client, "image", media.image(tmp_path / "a.png", size=size))
    assert code_of(response) == "INVALID_INPUT"


def test_image_largest_allowed_size(client: TestClient, tmp_path: Path) -> None:
    path = media.image(tmp_path / "a.png", size=(8000, 8000), mode="L")
    assert upload(client, "image", path).status_code == 200


def test_image_decompression_bomb_rejected(client: TestClient, tmp_path: Path) -> None:
    path = tmp_path / "bomb.png"
    Image.new("1", (20_000, 20_000)).save(path)
    response = upload(client, "image", path)
    assert code_of(response) == "INVALID_INPUT"


def test_image_exif_rotated_is_accepted(client: TestClient, tmp_path: Path) -> None:
    path = tmp_path / "a.jpg"
    exif = Image.Exif()
    exif[274] = 6  # Orientation: rotate 90 degrees
    Image.new("RGB", (96, 80), "red").save(path, exif=exif)
    assert upload(client, "image", path).status_code == 200


def test_image_same_input_gives_same_output(client: TestClient, tmp_path: Path) -> None:
    path = media.image(tmp_path / "a.png")
    first = upload(client, "image", path).json()["result"]
    second = upload(client, "image", path).json()["result"]
    assert first["overall"] == second["overall"]


@pytest.mark.parametrize("seconds", [0.5, 301])
def test_audio_duration_out_of_range(client: TestClient, tmp_path: Path, seconds: float) -> None:
    path = media.audio(tmp_path / "a.wav", seconds=seconds, rate=8000)
    assert code_of(upload(client, "audio", path)) == "DURATION_OUT_OF_RANGE"


def test_audio_stereo_44khz_accepted(client: TestClient, tmp_path: Path) -> None:
    path = media.audio(tmp_path / "a.wav", rate=44100, channels=2)
    assert upload(client, "audio", path).status_code == 202


def test_audio_corrupt_header(client: TestClient, tmp_path: Path) -> None:
    path = media.audio(tmp_path / "a.wav")
    data = bytearray(path.read_bytes())
    data[12:36] = b"\xff" * 24  # destroys the format description
    path.write_bytes(bytes(data))
    assert code_of(upload(client, "audio", path)) == "CORRUPT_FILE"


def test_video_without_audio_track_warns(client: TestClient, tmp_path: Path) -> None:
    created = upload(client, "video", media.video(tmp_path / "a.mp4", with_audio=False)).json()
    result = client.get(
        f"/api/v1/analyses/{created['analysis_id']}",
        headers={"X-Analysis-Token": created["access_token"]},
    ).json()
    assert "no_audio_track" in result["warning_messages"]
    assert [finding["detector"] for finding in result["findings"]] == ["video_face"]


def test_video_upright_phone_recording_accepted(client: TestClient, tmp_path: Path) -> None:
    path = media.video(tmp_path / "a.mp4", size="1080x1920", seconds=2)
    assert upload(client, "video", path).status_code == 202


def test_video_above_resolution_limit(client: TestClient, tmp_path: Path) -> None:
    path = media.video(tmp_path / "a.mp4", size="2560x1440", seconds=2)
    assert code_of(upload(client, "video", path)) == "INVALID_INPUT"


def test_video_variable_frame_rate_accepted(client: TestClient, tmp_path: Path) -> None:
    source = media.video(tmp_path / "a.mp4", rate="30")
    variable = tmp_path / "vfr.mp4"
    media.ffmpeg(
        "-i",
        str(source),
        "-vf",
        "select='not(mod(n,2))+lt(n,20)'",
        "-fps_mode",
        "vfr",
        "-c:a",
        "copy",
        str(variable),
    )
    assert upload(client, "video", variable).status_code == 202


def test_video_too_long(client: TestClient, tmp_path: Path) -> None:
    path = media.video(tmp_path / "a.mp4", seconds=121, size="64x64", rate="2")
    assert code_of(upload(client, "video", path)) == "DURATION_OUT_OF_RANGE"


def test_video_playlist_disguised_as_mp4_is_rejected(client: TestClient, tmp_path: Path) -> None:
    path = tmp_path / "a.mp4"
    path.write_text("#EXTM3U\n#EXTINF:5,\nhttp://example.invalid/x.ts\n")
    assert code_of(upload(client, "video", path)) == "MIME_MISMATCH"
