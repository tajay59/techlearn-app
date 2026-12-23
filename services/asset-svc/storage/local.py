import shutil
from pathlib import Path
from typing import IO

from fastapi.responses import FileResponse

from config import settings

from .base import StorageBackend


class LocalStorageBackend(StorageBackend):
    def save_stream(self, stream: IO[bytes], key: str) -> str:
        base = (
            Path(settings.videos_path)
            if key.startswith("videos/")
            else Path(settings.assets_path)
        )
        path = base / key
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("wb") as fh:
            shutil.copyfileobj(stream, fh)
        return str(path)

    def delete(self, stored_ref: str) -> None:
        Path(stored_ref).unlink(missing_ok=True)

    def exists(self, stored_ref: str) -> bool:
        return Path(stored_ref).exists()

    def serve_response(
        self, stored_ref: str, media_type: str, headers: dict[str, str]
    ) -> FileResponse:
        return FileResponse(stored_ref, media_type=media_type, headers=headers)

    def register(self, local_path: str, key: str) -> str:
        return local_path
