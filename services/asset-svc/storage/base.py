import io
from abc import ABC, abstractmethod
from typing import IO

from fastapi import Response


class StorageBackend(ABC):
    @abstractmethod
    def save_stream(self, stream: IO[bytes], key: str) -> str:
        """Persist a file-like object under relative key.
        Returns a stored reference used by all other methods."""
        ...

    def save(self, data: bytes, key: str) -> str:
        """Convenience wrapper: persist raw bytes by delegating to save_stream."""
        return self.save_stream(io.BytesIO(data), key)

    @abstractmethod
    def delete(self, stored_ref: str) -> None:
        """Delete the object at stored_ref. No-op if not found."""
        ...

    @abstractmethod
    def exists(self, stored_ref: str) -> bool:
        """Return True if the object exists."""
        ...

    @abstractmethod
    def serve_response(
        self, stored_ref: str, media_type: str, headers: dict[str, str]
    ) -> Response:
        """Return a FastAPI Response to serve the file (FileResponse for local,
        RedirectResponse to a presigned URL for S3)."""
        ...

    @abstractmethod
    def register(self, local_path: str, key: str) -> str:
        """Register a file that was written directly to the local filesystem
        (e.g. by FFmpeg). Local backend returns local_path unchanged. S3 backend
        uploads from local_path, deletes the local copy, and returns the S3 key."""
        ...
