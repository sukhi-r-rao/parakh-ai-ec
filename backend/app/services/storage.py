"""Object storage (S3 API).

Run ``python -m app.services.storage`` to create the private upload bucket.
"""

from collections.abc import Iterator
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from typing import Protocol

from minio import Minio

from app.config import get_settings

CHUNK = 256 * 1024


class Storage(Protocol):
    """What the application needs from object storage."""

    def put_file(self, key: str, path: Path, mime: str) -> None: ...

    def put_bytes(self, key: str, data: bytes, mime: str) -> None: ...

    def stream(self, key: str) -> Iterator[bytes]: ...

    def delete(self, key: str) -> None: ...


def get_client() -> Minio:
    """Build an S3 client from the settings."""
    settings = get_settings()
    return Minio(
        settings.s3_endpoint,
        access_key=settings.s3_access_key,
        secret_key=settings.s3_secret_key,
        secure=settings.s3_secure,
    )


def ensure_bucket(client: Minio, bucket: str) -> None:
    """Create the bucket if it does not exist. New buckets are private."""
    if not client.bucket_exists(bucket_name=bucket):
        client.make_bucket(bucket_name=bucket)


class MinioStorage:
    """Storage backed by MinIO."""

    def __init__(self, client: Minio, bucket: str) -> None:
        self.client = client
        self.bucket = bucket

    def put_file(self, key: str, path: Path, mime: str) -> None:
        self.client.fput_object(
            bucket_name=self.bucket, object_name=key, file_path=str(path), content_type=mime
        )

    def put_bytes(self, key: str, data: bytes, mime: str) -> None:
        self.client.put_object(
            bucket_name=self.bucket,
            object_name=key,
            data=BytesIO(data),
            length=len(data),
            content_type=mime,
        )

    def stream(self, key: str) -> Iterator[bytes]:
        response = self.client.get_object(bucket_name=self.bucket, object_name=key)
        try:
            yield from response.stream(CHUNK)
        finally:
            response.close()
            response.release_conn()

    def delete(self, key: str) -> None:
        # S3 treats deleting a missing object as success.
        self.client.remove_object(bucket_name=self.bucket, object_name=key)


@lru_cache
def get_storage() -> Storage:
    return MinioStorage(get_client(), get_settings().s3_bucket)


if __name__ == "__main__":
    ensure_bucket(get_client(), get_settings().s3_bucket)
