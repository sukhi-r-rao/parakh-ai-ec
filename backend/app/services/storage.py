"""Object storage (S3 API).

Run ``python -m app.services.storage`` to create the private upload bucket.
"""

from minio import Minio

from app.config import get_settings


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


if __name__ == "__main__":
    ensure_bucket(get_client(), get_settings().s3_bucket)
