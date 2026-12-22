from config import settings

from .base import StorageBackend
from .local import LocalStorageBackend


def _build() -> StorageBackend:
    if settings.storage_backend == "s3":
        from .s3 import S3StorageBackend

        return S3StorageBackend(
            bucket=settings.s3_bucket,
            region=settings.s3_region,
            endpoint_url=settings.s3_endpoint_url or None,
            access_key=settings.aws_access_key_id or None,
            secret_key=settings.aws_secret_access_key or None,
            cdn_base_url=settings.cdn_base_url or None,
        )
    return LocalStorageBackend()


storage: StorageBackend = _build()
