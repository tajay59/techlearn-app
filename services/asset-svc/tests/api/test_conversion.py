"""Who converts a video, and what is left behind, with a real MongoDB; FFmpeg,
Redis and Kafka are stood in for."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any

import pymongo
import pytest
from celery.exceptions import SoftTimeLimitExceeded
from samples import add_asset

from config import settings
from workers import purge_task, transcode_task

pytestmark = pytest.mark.asyncio

RETRIES = 3  # after the first try


def _kept(assets, asset_id: str) -> dict:
    doc = assets.find_one({"_id": asset_id})
    assert doc is not None
    return doc


@pytest.fixture
def worker(db, stored, monkeypatch):
    """Runs a job as the worker does: `worker(asset_id, job)`. `ran` and `events`
    say what happened; `convert` can be replaced."""
    sync = pymongo.MongoClient(settings.mongo_uri)
    made = SimpleNamespace(
        ran=[], events=[], convert=lambda _progress: (True, "/x.mp4")
    )

    def run_ffmpeg(asset_id, _path, progress):
        made.ran.append(asset_id)
        return made.convert(progress)

    monkeypatch.setattr(transcode_task, "_get_db", lambda: sync[db.name])
    monkeypatch.setattr(purge_task, "_get_db", lambda: sync[db.name])
    monkeypatch.setattr(purge_task, "_jobs_waiting", lambda: 0)
    monkeypatch.setattr(transcode_task, "_get_redis", lambda: None)
    monkeypatch.setattr(transcode_task, "_publish_progress", lambda *_a: None)
    monkeypatch.setattr(transcode_task, "run_ffmpeg", run_ffmpeg)
    monkeypatch.setattr(transcode_task, "extract_thumbnail", lambda *_a: None)
    monkeypatch.setattr(
        transcode_task,
        "_publish",
        lambda topic, event: made.events.append((topic, event)),
    )

    def run(asset_id: str, job: str = "job-1", retries: int = 0):
        task: Any = transcode_task.transcode_video
        task.push_request(id=job, retries=retries, called_directly=False)
        try:
            task.run(asset_id, "/original.mov", "u1")
        finally:
            task.pop_request()

    made.run = run
    yield made
    sync.close()


async def video(db, stored, **fields) -> str:
    fields = {"asset_type": "video", "transcode_status": "pending", **fields}
    return (await add_asset(db, stored.assets, **fields))["_id"]


async def test_a_video_queued_twice_is_converted_once(db, stored, worker):
    asset_id = await video(db, stored)
    worker.run(asset_id, "job-1")
    worker.run(asset_id, "job-2")
    assert worker.ran == [asset_id]
    assert [topic for topic, _ in worker.events] == ["asset.ready"]
    doc = await db.assets.find_one({"_id": asset_id})
    assert (doc["transcode_status"], doc["transcoded_path"]) == ("ready", "/x.mp4")
    assert "transcode_job" not in doc


async def test_a_second_job_leaves_a_running_one_alone(db, stored, worker):
    asset_id = await video(db, stored)

    def convert(progress):
        progress(40)
        worker.run(asset_id, "job-2")
        return True, "/x.mp4"

    worker.convert = convert
    worker.run(asset_id, "job-1")
    assert worker.ran == [asset_id]


async def test_a_job_that_was_cut_off_carries_on(db, stored, worker):
    asset_id = await video(
        db, stored, transcode_status="processing", transcode_job="job-1"
    )
    worker.run(asset_id, "job-1")
    assert worker.ran == [asset_id]


async def test_a_job_that_lost_its_video_changes_nothing(db, stored, worker):
    asset_id = await video(db, stored)

    def convert(_progress):
        # It gave no sign of life for long, so another job was started.
        purge_task._get_db().assets.update_one(
            {"_id": asset_id}, {"$set": {"transcode_job": "job-2"}}
        )
        return True, "/late.mp4"

    worker.convert = convert
    worker.run(asset_id, "job-1")
    doc = await db.assets.find_one({"_id": asset_id})
    assert (doc["transcode_status"], doc["transcoded_path"]) == ("processing", None)
    assert worker.events == []


async def test_the_uploader_reads_a_sentence_not_ffmpegs_words(db, stored, worker):
    worker.convert = lambda _progress: (False, "[libx264 @ 0x1] /var/techlearn/x")
    asset_id = await video(db, stored)
    worker.run(asset_id)
    doc = await db.assets.find_one({"_id": asset_id})
    assert (doc["transcode_status"], doc["error_message"]) == (
        "failed",
        transcode_task.FAILED,
    )
    assert worker.events[0][1]["error"] == transcode_task.FAILED


async def test_a_conversion_without_end_fails_and_is_not_tried_again(
    db, stored, worker
):
    def convert(_progress):
        raise SoftTimeLimitExceeded

    worker.convert = convert
    asset_id = await video(db, stored)
    worker.run(asset_id)
    doc = await db.assets.find_one({"_id": asset_id})
    assert doc["error_message"] == transcode_task.TOO_LONG


async def test_a_crash_fails_the_video_after_the_last_try(db, stored, worker):
    def convert(_progress):
        raise OSError("disk full")

    worker.convert = convert
    asset_id = await video(db, stored)
    with pytest.raises(OSError, match="disk full"):
        worker.run(asset_id, retries=RETRIES)
    doc = await db.assets.find_one({"_id": asset_id})
    assert (doc["transcode_status"], doc["error_message"]) == (
        "failed",
        transcode_task.BROKEN,
    )


async def test_a_conversion_cut_off_by_a_restart_is_queued_again(
    db, stored, jobs, worker
):
    now = datetime.now(UTC)
    old = {"uploaded_at": now - timedelta(hours=2), "transcode_status": "processing"}
    alive = await video(
        db,
        stored,
        **old,
        transcode_job="a",
        transcode_beat_at=now - timedelta(minutes=5),
    )
    silent = await video(
        db,
        stored,
        **old,
        transcode_job="b",
        transcode_beat_at=now - timedelta(minutes=31),
    )
    before_this_release = await video(db, stored, **old)
    purge_task.recover_stuck_pending()
    assert {job[0] for job in jobs} == {silent, before_this_release}
    doc = await db.assets.find_one({"_id": alive})
    assert (doc["transcode_status"], doc["transcode_job"]) == ("processing", "a")
    doc = await db.assets.find_one({"_id": silent})
    assert (doc["transcode_status"], "transcode_job" in doc) == ("pending", False)


async def test_progress_and_a_sign_of_life_are_kept(db, stored, worker, monkeypatch):
    seen = []
    asset_id = await video(db, stored)

    def convert(progress):
        assets = purge_task._get_db().assets
        first = _kept(assets, asset_id)["transcode_beat_at"]
        progress(None)
        assert _kept(assets, asset_id)["transcode_beat_at"] == first
        monkeypatch.setattr(transcode_task, "BEAT", 0)
        progress(None)  # the length isn't known, but it is alive
        progress(12)
        seen.append(_kept(assets, asset_id)["transcode_progress"])
        return True, "/x.mp4"

    worker.convert = convert
    worker.run(asset_id)
    assert seen == [12]
