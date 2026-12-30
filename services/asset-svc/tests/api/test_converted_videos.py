"""scripts/migrations/0011-converted-videos.py, with a real MongoDB and the real
FFmpeg."""

import importlib.util
import shutil
import subprocess
from pathlib import Path

import pytest
from pymongo import MongoClient
from samples import add_asset, content, remove

from config import settings

pytestmark = [
    pytest.mark.asyncio,
    pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs FFmpeg"),
]

MIGRATION = (
    Path(__file__).resolve().parents[4]
    / "scripts"
    / "migrations"
    / "0011-converted-videos.py"
)


@pytest.fixture
def module():
    spec = importlib.util.spec_from_file_location("converted_videos", MIGRATION)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def migrate(db, module):
    def run(apply: bool = True) -> dict[str, list[str]]:
        with MongoClient(settings.mongo_uri) as client:
            found = module.go_through(client[settings.mongo_db_name], apply)
        return {k: [label.split()[0] for label in v] for k, v in found.items()}

    return run


def clip(path: Path, colours: str = "yuv420p", *options: str) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(  # noqa: S603
        [  # noqa: S607
            *("ffmpeg", "-loglevel", "error", "-f", "lavfi"),
            *("-i", "testsrc2=size=64x48:rate=10:duration=1"),
            *("-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", colours),
            *(*options, str(path)),
        ],
        check=True,
    )
    return str(path)


def frames(path: str) -> str:
    return subprocess.run(  # noqa: S603
        [  # noqa: S607
            *("ffmpeg", "-loglevel", "error", "-i", path),
            *("-f", "framemd5", "-"),
        ],
        check=True,
        capture_output=True,
        text=True,
    ).stdout


async def test_old_copies_are_cleaned_or_converted_again(db, stored, module, migrate):
    async def video(name: str, status: str = "ready", copy: str | None = None) -> str:
        doc = await add_asset(
            db,
            stored.videos,
            original_name=name,
            asset_type="video",
            transcode_status=status,
            transcoded_path=copy,
            error_message="[libx264] profile" if status == "failed" else None,
        )
        return doc["_id"]

    folder = stored.videos / "transcoded"
    notes = ("-metadata", "creation_time=2026-12-01T10:00:00Z")
    noted = clip(folder / "noted.mp4", "yuv420p", *notes)
    fine = await video("fine", copy=clip(folder / "fine.mp4"))
    cleaned = await video("noted", copy=noted)
    colours = await video("colours", copy=clip(folder / "colours.mp4", "yuv444p"))
    failed = await video("failed", "failed")
    gone = await video("gone", "failed")
    doc = await db.assets.find_one({"_id": gone})
    remove(doc["storage_path"])
    waiting = await video("waiting", "pending")

    before = await db.assets.find().sort("_id", 1).to_list(None)
    data, picture = content(noted), frames(noted)
    expected = {"cleaned": [cleaned], "queued": [colours, failed], "skipped": [gone]}
    assert migrate(apply=False) == expected
    assert await db.assets.find().sort("_id", 1).to_list(None) == before
    assert content(noted) == data

    assert migrate() == expected
    assert module._look(Path(noted)) == ("yuv420p", set())
    assert frames(noted) == picture
    assert b"2026-12-01" not in content(noted)
    assert not [name for name in stored.all() if ".part" in name]
    status = {
        d["_id"]: (d["transcode_status"], d["error_message"])
        async for d in db.assets.find()
    }
    assert status == {
        fine: ("ready", None),
        cleaned: ("ready", None),
        colours: ("pending", None),
        failed: ("pending", None),
        gone: ("failed", "[libx264] profile"),
        waiting: ("pending", None),
    }
    doc = await db.assets.find_one({"_id": colours})
    assert doc["transcoded_path"]  # readers keep it until the new one is there
    assert migrate() == {"cleaned": [], "queued": [], "skipped": [gone]}


async def test_a_copy_that_cannot_be_written_again_stays(
    db, stored, module, migrate, monkeypatch
):
    path = clip(
        stored.videos / "transcoded" / "a.mp4", "yuv420p", "-metadata", "title=Home"
    )
    doc = await add_asset(
        db,
        stored.videos,
        asset_type="video",
        transcode_status="ready",
        transcoded_path=path,
    )
    data = content(path)
    monkeypatch.setattr(module, "_without_notes", lambda _path: False)
    assert migrate() == {"cleaned": [], "queued": [], "skipped": [doc["_id"]]}
    assert content(path) == data


async def test_the_script_reports_and_records_itself(
    db, stored, module, monkeypatch, capsys
):
    monkeypatch.setattr(module.os, "geteuid", lambda: 10001)
    await add_asset(db, stored.videos, asset_type="video", transcode_status="failed")
    assert module.main([]) == 0
    assert "Nothing changed" in capsys.readouterr().out
    assert await db.schema_migrations.find_one({"_id": module.NAME}) is None
    assert module.main(["--apply"]) == 0
    assert "0 cleaned, 1 queued, 0 skipped" in capsys.readouterr().out
    assert await db.schema_migrations.find_one({"_id": module.NAME})
    monkeypatch.setattr(module.os, "geteuid", lambda: 0)
    assert module.main(["--apply"]) == 1
    monkeypatch.setattr(settings, "storage_backend", "s3")
    assert module.main(["--apply"]) == 1


async def test_a_file_that_is_no_video_has_no_colours(module, tmp_path):
    broken = tmp_path / "x.mp4"
    broken.write_bytes(b"no video")
    assert module._look(broken) == (None, set())
