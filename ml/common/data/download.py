"""Download and unpack a dataset archive.

Downloads can be stopped and started again: the part already on disk is kept and the
rest is requested with an HTTP range. Zip files are unpacked only if every name stays
inside the target folder.
"""

import hashlib
import http.client
import shutil
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

CHUNK = 1024 * 1024


def _total_size(response: http.client.HTTPResponse, start: int) -> int | None:
    """Full size of the file, from Content-Range (206) or Content-Length (200)."""
    if response.status == 206:
        total = (response.headers.get("Content-Range") or "").rpartition("/")[2]
        return int(total) if total.isdigit() else None
    length = response.headers.get("Content-Length")
    return int(length) if length and length.isdigit() else None


def fetch(
    url: str,
    target: Path,
    sha256: str | None = None,
    md5: str | None = None,
    attempts: int = 30,
    wait: float = 5.0,
) -> Path:
    """Download `url` to `target`, continuing a partial file after a dropped connection
    and trying again, with growing pauses, when the server answers 429 or 5xx.

    The file is accepted only when its size matches what the server announced, and its
    checksum matches if one is given. A short download is never reported as success.
    """
    if not url.startswith("https://") and not url.startswith("http://127.0.0.1"):
        raise ValueError("Only https downloads are allowed")
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(target.name + ".part")
    total: int | None = None
    for attempt in range(attempts):
        start = part.stat().st_size if part.exists() else 0
        if total is not None and start >= total:
            break
        request = urllib.request.Request(url, headers={"Range": f"bytes={start}-"} if start else {})
        try:
            with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310
                resumed = response.status == 206
                total = _total_size(response, start if resumed else 0) or total
                with part.open("ab" if resumed else "wb") as handle:
                    shutil.copyfileobj(response, handle, CHUNK)
        except urllib.error.HTTPError as error:
            if error.code == 416 and start:  # the file on disk is already complete
                break
            if error.code in (429, 500, 502, 503, 504):  # the server is busy: try again
                time.sleep(min(wait * 2**attempt, 120))
                continue
            raise
        except (OSError, http.client.HTTPException):
            continue  # dropped connection: ask again from where the file ends
        if total is None:
            break  # the server did not say how long the file is; nothing to compare
    size = part.stat().st_size if part.exists() else 0
    if total is not None and size != total:
        raise OSError(f"{url}: received {size} of {total} bytes after {attempts} attempts")
    if sha256 and file_sha256(part) != sha256.lower():
        part.unlink()
        raise ValueError(f"{url}: the downloaded file does not match its checksum")
    if md5 and file_md5(part) != md5.lower():
        part.unlink()
        raise ValueError(f"{url}: the downloaded file does not match its checksum")
    part.replace(target)
    return target


def file_md5(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "md5").hexdigest()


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
