"""Following a video's conversion: its status, a retry, the live stream and
the worker's jobs (ADR-0014, PRD MED-2)."""

import asyncio
import json

import pytest
from samples import ASSETS, add_asset

from techlearn_common.testing import any_redis

pytestmark = pytest.mark.asyncio


async def add_video(db, stored, status: str, owner: str = "someone", **fields) -> dict:
    return await add_asset(
        db,
        stored.assets,
        owner,
        asset_type="video",
        transcode_status=status,
        **fields,
    )


async def stream_token(api, asset_id: str, user) -> str:
    r = await api.post(f"{ASSETS}/{asset_id}/events/token", headers=user.headers)
    assert r.status_code == 200, r.text
    return r.json()["token"]


async def stream(api, asset_id: str, token: str):
    return await api.get(f"{ASSETS}/{asset_id}/events", params={"token": token})


def events(response) -> list[dict]:
    return [
        json.loads(line.removeprefix("data: "))
        for line in response.text.split("\n\n")
        if line
    ]


async def test_the_status_of_a_video(api, db, stored, tokens):
    doc = await add_video(
        db,
        stored,
        "failed",
        transcode_progress=40,
        transcode_codec="h264",
        error_message="moov atom not found",
    )
    r = await api.get(
        f"{ASSETS}/{doc['_id']}/status", headers=tokens.user("author").headers
    )
    assert r.json() == {
        "id": doc["_id"],
        "transcode_status": "failed",
        "transcode_progress": 40,
        "transcode_codec": "h264",
        "error_message": "moov atom not found",
    }


async def test_a_failed_video_can_be_converted_again(api, db, stored, tokens, jobs):
    author, editor = tokens.user("author"), tokens.user("editor")
    doc = await add_video(
        db, stored, "failed", author.id, transcode_progress=40, error_message="broken"
    )
    r = await api.post(f"{ASSETS}/{doc['_id']}/retry-transcode", headers=editor.headers)
    assert r.status_code == 202
    after = await db.assets.find_one({"_id": doc["_id"]})
    assert [
        after[k] for k in ("transcode_status", "transcode_progress", "error_message")
    ] == ["pending", None, None]
    # The job names the uploader, who is told how it ends (NTF-6).
    assert jobs == [(doc["_id"], doc["storage_path"], author.id)]


@pytest.mark.parametrize("status", ["pending", "processing", "ready"])
async def test_only_a_failed_video_can_be_retried(
    api, db, stored, tokens, jobs, status
):
    doc = await add_video(db, stored, status)
    r = await api.post(
        f"{ASSETS}/{doc['_id']}/retry-transcode", headers=tokens.user("admin").headers
    )
    assert (r.status_code, r.json()["detail"]) == (
        400,
        "Only failed transcodes can be retried",
    )
    assert jobs == []


async def test_a_pdf_has_nothing_to_retry(api, db, stored, tokens, jobs):
    doc = await add_asset(db, stored.assets)
    r = await api.post(
        f"{ASSETS}/{doc['_id']}/retry-transcode", headers=tokens.user("admin").headers
    )
    assert (r.status_code, r.json()["detail"]) == (400, "Asset is not a video")
    assert jobs == []


# ---------------------------------------------------------------- the live stream


@pytest.mark.parametrize("status", ["ready", "failed", "n_a"])
async def test_the_stream_of_a_finished_video_is_one_event(
    api, db, stored, tokens, status
):
    author = tokens.user("author")
    doc = await add_video(db, stored, status, author.id, transcode_progress=100)
    r = await stream(api, doc["_id"], await stream_token(api, doc["_id"], author))
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/event-stream")
    assert r.headers["cache-control"] == "no-cache"
    assert events(r) == [{"status": status, "progress": 100}]


async def test_the_stream_relays_the_worker_until_the_video_is_done(
    api, db, stored, tokens
):
    author = tokens.user("author")
    doc = await add_video(db, stored, "processing", author.id)
    token = await stream_token(api, doc["_id"], author)
    channel = f"asset:{doc['_id']}:progress"

    async with any_redis() as redis:

        async def listeners() -> int:
            return (await redis.pubsub_numsub(channel))[0][1]

        reading = asyncio.create_task(stream(api, doc["_id"], token))
        try:
            async with asyncio.timeout(10):
                # Redis says when the stream listens; there is no event to wait for.
                while not await listeners():  # noqa: ASYNC110
                    await asyncio.sleep(0.01)
                sent = [
                    {"status": "processing", "progress": 50},
                    {"status": "ready", "progress": 100},
                    {"status": "processing", "progress": 1},  # after the end
                ]
                for event in sent:
                    await redis.publish(channel, json.dumps(event))
                r = await reading
                # And the subscription is given back.
                while await listeners():  # noqa: ASYNC110
                    await asyncio.sleep(0.01)
        finally:
            reading.cancel()
    assert events(r) == sent[:2]


async def test_a_stream_token_works_once_for_one_file_and_not_for_long(
    api, db, stored, tokens
):
    editor = tokens.user("editor")
    doc, other = [await add_video(db, stored, "ready") for _ in range(2)]

    token = await stream_token(api, doc["_id"], editor)
    async with any_redis() as redis:
        assert 0 < await redis.ttl(f"sse_token:{token}") <= 30
    assert (await stream(api, doc["_id"], token)).status_code == 200
    assert (await stream(api, doc["_id"], token)).status_code == 401

    token = await stream_token(api, doc["_id"], editor)
    assert (await stream(api, other["_id"], token)).status_code == 403
    assert (await stream(api, doc["_id"], token)).status_code == 401  # used up

    assert (await stream(api, doc["_id"], "made-up")).status_code == 401
    assert (await api.get(f"{ASSETS}/{doc['_id']}/events")).status_code == 422

    token = await stream_token(api, doc["_id"], editor)
    await db.assets.delete_one({"_id": doc["_id"]})
    assert (await stream(api, doc["_id"], token)).status_code == 404


# ---------------------------------------------------------------- the worker


async def test_the_jobs_the_worker_is_busy_with(api, tokens, monkeypatch):
    from celery_app import celery_app

    class Inspector:
        def active(self):
            return {"worker-1": [{"args": ["video-1", "/path"]}, {"args": []}]}

    monkeypatch.setattr(celery_app.control, "inspect", lambda timeout: Inspector())
    r = await api.get(f"{ASSETS}/workers/status", headers=tokens.user("editor").headers)
    assert r.json() == {
        "total": 4,
        "active": 2,
        "jobs": [
            {"asset_id": "video-1", "progress": None},
            {"asset_id": "unknown", "progress": None},
        ],
    }
