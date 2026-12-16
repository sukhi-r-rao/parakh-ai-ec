"""Download and unpack a dataset archive.

Downloads can be stopped and started again: the part already on disk is kept and the
rest is requested with an HTTP range. Zip files are unpacked only if every name stays
inside the target folder.
"""

import hashlib
import shutil
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

CHUNK = 1024 * 1024


def fetch(url: str, target: Path, sha256: str | None = None) -> Path:
    """Download `url` to `target`, continuing a partial file. Verifies `sha256` if given."""
    if not url.startswith("https://") and not url.startswith("http://127.0.0.1"):
        raise ValueError("Only https downloads are allowed")
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(target.name + ".part")
    start = part.stat().st_size if part.exists() else 0
    request = urllib.request.Request(url, headers={"Range": f"bytes={start}-"} if start else {})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310
            mode = "ab" if response.status == 206 else "wb"
            with part.open(mode) as handle:
                shutil.copyfileobj(response, handle, CHUNK)
    except urllib.error.HTTPError as error:
        if error.code != 416 or not start:  # 416: the file on disk is already complete
            raise
    if sha256 and file_sha256(part) != sha256.lower():
        part.unlink()
        raise ValueError(f"{url}: the downloaded file does not match its checksum")
    part.replace(target)
    return target


def file_sha256(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def safe_extract(archive: Path, folder: Path) -> list[Path]:
    """Unpack a zip into `folder`. Raises if any name would land outside it."""
    folder = folder.resolve()
    written = []
    with zipfile.ZipFile(archive) as bundle:
        for info in bundle.infolist():
            destination = (folder / info.filename).resolve()
            if not destination.is_relative_to(folder):
                raise ValueError(f"{archive}: {info.filename!r} would be written outside {folder}")
        for info in bundle.infolist():
            bundle.extract(info, folder)
            written.append(folder / info.filename)
    return written
