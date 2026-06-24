"""S3 / Cloudflare R2 client (both expose an S3-compatible API).

Photos are never made public: every read/write goes through a short-lived
presigned URL generated here, per project-plan.md section 4 and 5.
"""

import boto3

from app.core.config import get_settings

settings = get_settings()


class StorageNotConfiguredError(RuntimeError):
    """Raised when STORAGE_BUCKET/credentials haven't been set yet — see
    project-plan.md section 13 (S3 vs Cloudflare R2 still undecided)."""


def _ensure_configured() -> None:
    if not settings.storage_bucket:
        raise StorageNotConfiguredError("STORAGE_BUCKET is not configured")


def get_s3_client():
    return boto3.client(
        "s3",
        endpoint_url=settings.storage_endpoint_url or None,
        aws_access_key_id=settings.storage_access_key_id or None,
        aws_secret_access_key=settings.storage_secret_access_key or None,
        region_name=settings.storage_region,
    )


def generate_presigned_put_url(*, object_key: str, expires_in: int = 300) -> str:
    _ensure_configured()
    client = get_s3_client()
    return client.generate_presigned_url(
        "put_object",
        Params={"Bucket": settings.storage_bucket, "Key": object_key, "ServerSideEncryption": "AES256"},
        ExpiresIn=expires_in,
    )


def generate_presigned_get_url(*, object_key: str, expires_in: int = 300) -> str:
    _ensure_configured()
    client = get_s3_client()
    return client.generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.storage_bucket, "Key": object_key},
        ExpiresIn=expires_in,
    )


def upload_bytes(*, object_key: str, data: bytes, content_type: str) -> None:
    """Direct server-side upload — for content the backend already has in
    memory (e.g. a generated PDF), unlike photos where the client uploads
    via a presigned PUT URL."""
    _ensure_configured()
    client = get_s3_client()
    client.put_object(
        Bucket=settings.storage_bucket,
        Key=object_key,
        Body=data,
        ContentType=content_type,
        ServerSideEncryption="AES256",
    )
