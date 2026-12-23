"""Throwaway settings so the app can be imported without MongoDB, Redis or
Kafka; the same values as tests/service_smoke/conftest.py, which also
overwrites them, so the run doesn't depend on the shell's environment."""

import os
from pathlib import Path

import pytest

for key, value in {
    "TOKEN_SIGNING_KEY": "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",  # the all-zero test key
    "TOKEN_PUBLIC_KEYS": "O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik",
    "MONGO_URI": "mongodb://127.0.0.1:1/techlearn-smoke",
    "REDIS_URL": "redis://127.0.0.1:1/0",
    "KAFKA_BOOTSTRAP_SERVERS": "127.0.0.1:1",
}.items():
    os.environ[key] = value

# The API test fixtures (api, db, kafka_events, tokens), for tests/api/.
pytest_plugins = ["techlearn_common.testing"]


class StoredFiles:
    """The two storage folders of one test."""

    def __init__(self, root: Path):
        self.assets = root / "assets"
        self.videos = root / "videos"

    def all(self) -> set[str]:
        """Every stored file, as a path like `assets/images/originals/x.png`."""
        root = self.assets.parent
        return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}


@pytest.fixture(autouse=True)
def stored(tmp_path, monkeypatch) -> StoredFiles:
    """Local storage in folders of this test's own. Always on, so no test can
    write to the real folders."""
    from config import settings

    files = StoredFiles(tmp_path / "storage")
    monkeypatch.setattr(settings, "assets_path", str(files.assets))
    monkeypatch.setattr(settings, "videos_path", str(files.videos))
    return files


@pytest.fixture(autouse=True)
def jobs(monkeypatch) -> list[tuple]:
    """The video jobs that were queued, as (asset ID, stored original,
    uploader). Always on: nothing is ever sent to Celery."""
    from workers.transcode_task import transcode_video

    queued: list[tuple] = []

    def delay(asset_id, storage_path, uploaded_by=None):
        queued.append((asset_id, storage_path, uploaded_by))

    monkeypatch.setattr(transcode_video, "delay", delay)
    return queued
