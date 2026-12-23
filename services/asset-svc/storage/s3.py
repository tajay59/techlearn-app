from pathlib import Path
from typing import IO

from fastapi import Response

from .base import StorageBackend


class S3StorageBackend(StorageBackend):
    def __init__(
        self,
        bucket: str,
        region: str = "us-east-1",
        endpoint_url: str | None = None,
        access_key: str | None = None,
        secret_key: str | None = None,
        cdn_base_url: str | None = None,
    ):
        import boto3  # optional dependency — install boto3 to use this backend

        self._bucket = bucket
        self._cdn_base_url = cdn_base_url.rstrip("/") if cdn_base_url else None
        self._s3 = boto3.client(
            "s3",
            region_name=region,
            endpoint_url=endpoint_url,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
        )

    def save_stream(self, stream: IO[bytes], key: str) -> str:
        self._s3.upload_fileobj(stream, self._bucket, key)
        return key

    def delete(self, stored_ref: str) -> None:
        try:
            self._s3.delete_object(Bucket=self._bucket, Key=stored_ref)
        except Exception:
            pass

    def exists(self, stored_ref: str) -> bool:
        try:
            self._s3.head_object(Bucket=self._bucket, Key=stored_ref)
            return True
        except Exception:
            return False

    def serve_response(
        self, stored_ref: str, media_type: str, headers: dict[str, str]
    ) -> Response:
        from fastapi.responses import RedirectResponse

        if self._cdn_base_url:
            # Public CDN (R2 + Cloudflare): permanent redirect, no signing required.
            # Cloudflare caches the response; the client follows once and is served
            # from the nearest edge PoP on every subsequent request.
            url = f"{self._cdn_base_url}/{stored_ref}"
            return RedirectResponse(url=url, status_code=301)
        # Fallback: direct S3 presigned URL (1-hour expiry)
        url = self._s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": self._bucket, "Key": stored_ref},
            ExpiresIn=3600,
        )
        return RedirectResponse(url=url, status_code=302)

    def register(self, local_path: str, key: str) -> str:
        with open(local_path, "rb") as fh:
            self._s3.upload_fileobj(fh, self._bucket, key)
        Path(local_path).unlink(missing_ok=True)
        return key
