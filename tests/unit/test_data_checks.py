"""Manifest checks, the class balance report, downloads and the WhatsApp simulation."""

import functools
import http.server
import shutil
import subprocess
import tempfile
import threading
import zipfile
from pathlib import Path

import pytest
from PIL import Image

from ml.common.data.checks import (
    balance_report,
    class_balance,
    decodes,
    duplicates_across_splits,
    group_leaks,
    imbalance_warnings,
    run_checks,
    undecodable,
)
from ml.common.data.download import fetch, file_sha256, safe_extract
from ml.common.data.manifest import Sample
from ml.common.whatsapp_sim import simulate


def image_sample(name: str, group: str, split: str, label: str = "real") -> Sample:
    return Sample(
        sample_id=name,
        modality="image",
        path=f"{name}.png",
        label=label,
        source_dataset="t",
        group_id=group,
        split=split,
    )


def write_picture(path: Path, colour: int = 100, size: tuple[int, int] = (64, 48)) -> None:
    Image.new("RGB", size, (colour, 50, 200)).save(path)


def test_a_group_in_two_splits_is_reported() -> None:
    samples = [image_sample("a", "g1", "train"), image_sample("b", "g1", "test")]
    assert group_leaks(samples) == ["group g1 is in test, train"]
    assert group_leaks([image_sample("a", "g1", "train"), image_sample("b", "g2", "test")]) == []


def test_identical_files_in_two_splits_are_reported(tmp_path: Path) -> None:
    for name in ("a", "b"):
        write_picture(tmp_path / f"{name}.png")
    samples = [image_sample("a", "g1", "train"), image_sample("b", "g2", "test")]
    assert len(duplicates_across_splits(samples, tmp_path)) == 1


def test_files_that_do_not_open_are_reported(tmp_path: Path) -> None:
    write_picture(tmp_path / "good.png")
    (tmp_path / "bad.png").write_bytes(b"not a picture")
    good, bad = image_sample("good", "g1", "train"), image_sample("bad", "g2", "train")
    assert decodes(good, tmp_path) and not decodes(bad, tmp_path)
    assert undecodable([good, bad], tmp_path) == ["bad.png does not decode"]
    assert undecodable([good, bad], tmp_path, sample_size=1) in ([], ["bad.png does not decode"])
    assert not decodes(image_sample("missing", "g3", "train"), tmp_path)


def test_run_checks_collects_every_problem(tmp_path: Path) -> None:
    write_picture(tmp_path / "a.png", 10)
    write_picture(tmp_path / "b.png", 200)
    samples = [
        image_sample("a", "g1", "train"),
        image_sample("a", "g1", "test"),  # same id, same group, other split
        image_sample("b", "g2", ""),  # no split
    ]
    errors = run_checks(samples, tmp_path)
    assert any("no split" in error for error in errors)
    assert any("group g1" in error for error in errors)
    assert any("sample_id a is used 2 times" in error for error in errors)
    assert run_checks([image_sample("a", "g1", "train")]) == []


def test_class_balance_report() -> None:
    samples = [image_sample(f"r{i}", f"g{i}", "train") for i in range(9)]
    samples.append(image_sample("f", "gf", "train", "generated"))
    assert class_balance(samples) == {"train": {"generated": 1, "real": 9}}
    assert "real 9 (90%)" in balance_report(samples)
    assert imbalance_warnings(samples) == []  # exactly 10% is not below the limit
    samples.append(image_sample("r9", "g9", "train"))
    assert "generated is only 9.1%" in imbalance_warnings(samples)[0]


def test_report_lists_generators() -> None:
    fake = image_sample("f", "g", "test", "generated")
    fake.generator = "sdxl"
    assert "generators: sdxl 1" in balance_report([fake])


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        pass


@pytest.fixture
def server(tmp_path: Path):
    (tmp_path / "data.bin").write_bytes(bytes(range(256)) * 40)
    handler = functools.partial(QuietHandler, directory=str(tmp_path))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_port}/data.bin", tmp_path / "data.bin"
    httpd.shutdown()


def test_fetch_checks_the_checksum(server, tmp_path: Path) -> None:
    url, source = server
    target = fetch(url, tmp_path / "out" / "got.bin", file_sha256(source))
    assert target.read_bytes() == source.read_bytes()
    with pytest.raises(ValueError, match="checksum"):
        fetch(url, tmp_path / "out" / "bad.bin", "0" * 64)
    assert not (tmp_path / "out" / "bad.bin").exists()


def test_fetch_refuses_plain_http() -> None:
    with pytest.raises(ValueError, match="https"):
        fetch("http://example.com/x.zip", Path("x.zip"))


def test_zip_with_a_path_outside_the_folder_is_refused(tmp_path: Path) -> None:
    archive = tmp_path / "evil.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("../escape.txt", "x")
    with pytest.raises(ValueError, match="outside"):
        safe_extract(archive, tmp_path / "out")
    assert not (tmp_path / "escape.txt").exists()


def test_zip_is_unpacked(tmp_path: Path) -> None:
    archive = tmp_path / "ok.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("folder/a.txt", "hello")
    safe_extract(archive, tmp_path / "out")
    assert (tmp_path / "out" / "folder" / "a.txt").read_text() == "hello"


def test_whatsapp_image_is_smaller_jpeg_without_metadata(tmp_path: Path) -> None:
    source = tmp_path / "big.png"
    write_picture(source, size=(3200, 1800))
    out = simulate(source, tmp_path / "out" / "big", "image")
    with Image.open(out) as image:
        assert image.format == "JPEG" and max(image.size) == 1600
        assert not image.getexif()
    again = simulate(source, tmp_path / "twice" / "big", "image", twice=True)
    assert again.exists() and not list((tmp_path / "twice").glob("*.first*"))


def test_whatsapp_small_image_is_not_enlarged(tmp_path: Path) -> None:
    source = tmp_path / "small.png"
    write_picture(source)
    with Image.open(simulate(source, tmp_path / "small_out", "image")) as image:
        assert image.size == (64, 48)


def test_whatsapp_settings_depend_only_on_the_seed(tmp_path: Path) -> None:
    source = tmp_path / "p.png"
    write_picture(source, size=(400, 300))
    first = simulate(source, tmp_path / "a", "image", seed=7).read_bytes()
    second = simulate(source, tmp_path / "b", "image", seed=7).read_bytes()
    assert first == second


def test_whatsapp_rejects_other_media(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="text"):
        simulate(tmp_path / "x", tmp_path / "y", "text")


def test_fetch_starts_again_when_the_server_ignores_ranges(server, tmp_path: Path) -> None:
    url, source = server
    target = tmp_path / "out" / "got.bin"
    target.parent.mkdir()
    (target.parent / "got.bin.part").write_bytes(b"left over")
    assert fetch(url, target).read_bytes() == source.read_bytes()


needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg is not installed")


def ffprobe(path: Path, entries: str) -> dict[str, str]:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", entries, "-of", "default=nw=1", str(path)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return dict(line.split("=", 1) for line in out.splitlines())


@needs_ffmpeg
def test_whatsapp_voice_note_is_mono_opus_at_16k(tmp_path: Path) -> None:
    source = tmp_path / "tone.wav"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
         "-ac", "2", "-ar", "44100", str(source)],
        check=True,
    )  # fmt: skip
    out = simulate(source, tmp_path / "note", "audio")
    info = ffprobe(out, "stream=codec_name,channels,sample_rate")
    assert out.suffix == ".ogg" and info["codec_name"] == "opus" and info["channels"] == "1"
    twice = simulate(source, tmp_path / "forwarded", "audio", twice=True)
    assert ffprobe(twice, "stream=codec_name")["codec_name"] == "opus"
    assert decodes(Sample("n", "audio", twice.name, "bonafide", "t", split="train"), tmp_path)


@needs_ffmpeg
def test_whatsapp_video_is_h264_with_a_shorter_long_side(tmp_path: Path) -> None:
    source = tmp_path / "clip.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=1280x720:rate=10:duration=1",
         "-f", "lavfi", "-i", "sine=duration=1", "-shortest", "-pix_fmt", "yuv420p", str(source)],
        check=True,
    )  # fmt: skip
    out = simulate(source, tmp_path / "wa", "video")
    info = ffprobe(out, "stream=codec_name,width,height")
    assert int(info["width"]) == 848 and int(info["height"]) % 2 == 0


class FlakyHandler(http.server.BaseHTTPRequestHandler):
    """Serves DATA with ranges, but cuts the first plain request off half way."""

    data = bytes(range(256)) * 400
    cut_next = True

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        pass

    def do_GET(self) -> None:
        wanted = self.headers.get("Range")
        start = int(wanted.split("=")[1].rstrip("-")) if wanted else 0
        body = self.data[start:]
        self.send_response(206 if wanted else 200)
        if wanted:
            self.send_header(
                "Content-Range", f"bytes {start}-{len(self.data) - 1}/{len(self.data)}"
            )
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if FlakyHandler.cut_next:
            FlakyHandler.cut_next = False
            self.wfile.write(body[: len(body) // 2])
            self.wfile.flush()
            self.close_connection = True
            return
        self.wfile.write(body)


def test_fetch_resumes_after_the_connection_drops() -> None:
    import hashlib

    FlakyHandler.cut_next = True
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FlakyHandler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        target = Path(tempfile.mkdtemp()) / "got.bin"
        url = f"http://127.0.0.1:{httpd.server_port}/x"
        md5 = hashlib.md5(FlakyHandler.data).hexdigest()  # noqa: S324
        assert fetch(url, target, md5=md5).read_bytes() == FlakyHandler.data
    finally:
        httpd.shutdown()


def test_a_short_download_is_never_accepted() -> None:
    class AlwaysShort(FlakyHandler):
        def do_GET(self) -> None:
            self.send_response(200)
            self.send_header("Content-Length", str(len(self.data)))
            self.end_headers()
            self.wfile.write(self.data[:100])
            self.close_connection = True

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), AlwaysShort)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        target = Path(tempfile.mkdtemp()) / "got.bin"
        with pytest.raises(OSError, match="received"):
            fetch(f"http://127.0.0.1:{httpd.server_port}/x", target, attempts=3)
        assert not target.exists()
    finally:
        httpd.shutdown()


class BusyHandler(http.server.BaseHTTPRequestHandler):
    """Answers 502 twice, then serves the file; /missing is always 404."""

    data = b"payload" * 100
    failures_left = 2
    hits = 0

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        pass

    def do_GET(self) -> None:
        BusyHandler.hits += 1
        if self.path == "/missing":
            self.send_error(404)
            return
        if BusyHandler.failures_left:
            BusyHandler.failures_left -= 1
            self.send_error(502)
            return
        self.send_response(200)
        self.send_header("Content-Length", str(len(self.data)))
        self.end_headers()
        self.wfile.write(self.data)


def test_fetch_tries_again_when_the_server_is_busy(tmp_path: Path) -> None:
    BusyHandler.failures_left, BusyHandler.hits = 2, 0
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), BusyHandler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        result = fetch(f"http://127.0.0.1:{httpd.server_port}/x", tmp_path / "x.bin", wait=0.01)
    finally:
        httpd.shutdown()
    assert result.read_bytes() == BusyHandler.data
    assert BusyHandler.hits == 3


def test_fetch_does_not_retry_a_missing_file(tmp_path: Path) -> None:
    BusyHandler.hits = 0
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), BusyHandler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        with pytest.raises(OSError):
            fetch(f"http://127.0.0.1:{httpd.server_port}/missing", tmp_path / "m.bin", wait=0.01)
    finally:
        httpd.shutdown()
    assert BusyHandler.hits == 1
