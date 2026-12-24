"""Uploads with the same content share one set of files (DATA-1, Data Schema
8.3 and 13.5): deleting one never takes the files of another, and the last one
takes them with it. By hand and by the nightly purge."""

import asyncio
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from bson import ObjectId
from samples import (
    ASSETS,
    add_asset,
    content,
    mp4,
    pdf,
    picture,
    purge,
    to_trash,
    uploaded,
)

from routers import assets as router
from storage import storage
from workers.purge_task import purge_trash

pytestmark = pytest.mark.asyncio


async def nightly_purge(db, *asset_ids: str) -> None:
    """The purge at 03:00, eight days after these went to the trash."""
    await db.assets.update_many(
        {"_id": {"$in": asset_ids}},
        {"$set": {"deleted_at": datetime.now(UTC) - timedelta(days=8)}},
    )
    await asyncio.to_thread(purge_trash)


async def two_uploads(api, tokens, data: bytes) -> list[str]:
    return [await uploaded(api, tokens.user("author"), data) for _ in range(2)]


async def test_the_same_content_is_stored_once(api, db, stored, tokens):
    first_author, second_author = tokens.user("author"), tokens.user("author")
    first = await uploaded(api, first_author, picture(), "one.png")
    files = stored.all()

    r = await api.post(
        ASSETS,
        files={"file": ("two.png", picture(), "image/png")},
        headers=second_author.headers,
    )
    second = r.json()["asset_id"]
    assert (r.status_code, r.json()) == (
        202,
        {
            "asset_id": second,
            "public_url": f"/media/{second}",
            "status": "n_a",
            "deduplicated": True,
        },
    )
    assert second != first
    assert stored.all() == files
    a = await db.assets.find_one({"_id": first})
    b = await db.assets.find_one({"_id": second})
    own = {"_id", "filename", "original_name", "public_url"}
    own |= {"uploaded_by", "uploaded_at"}
    assert {k: v for k, v in a.items() if k not in own} == {
        k: v for k, v in b.items() if k not in own
    }
    assert (b["original_name"], b["uploaded_by"]) == ("two.png", second_author.id)


@pytest.mark.parametrize("nightly", [False, True], ids=["by hand", "nightly"])
@pytest.mark.parametrize("gone", [0, 1], ids=["first upload", "second upload"])
async def test_deleting_one_upload_keeps_the_files_the_other_uses(
    api, db, stored, tokens, gone, nightly
):
    admin = tokens.user("admin")
    ids = await two_uploads(api, tokens, picture())
    files = stored.all()
    assert len(files) == 3

    async def delete_for_good(asset_id):
        await to_trash(api, asset_id, admin)
        if nightly:
            await nightly_purge(db, asset_id)
        else:
            assert (await purge(api, asset_id, admin)).status_code == 204
        assert await db.assets.find_one({"_id": asset_id}) is None

    await delete_for_good(ids[gone])
    assert stored.all() == files
    for path in (f"/media/{ids[1 - gone]}", f"{ASSETS}/{ids[1 - gone]}/serve"):
        served = await api.get(f"{path}?variant=original", headers=admin.headers)
        assert served.status_code == 200
    assert served.content == picture()

    await delete_for_good(ids[1 - gone])
    assert stored.all() == set()


async def test_an_upload_in_the_trash_still_holds_its_files(api, db, stored, tokens):
    admin = tokens.user("admin")
    first, second = await two_uploads(api, tokens, pdf())
    files = stored.all()
    await to_trash(api, first, admin)
    await to_trash(api, second, admin)
    assert (await purge(api, first, admin)).status_code == 204
    assert stored.all() == files

    r = await api.post(f"{ASSETS}/{second}/restore", headers=admin.headers)
    assert r.status_code == 200
    assert (await api.get(f"/media/{second}")).content == pdf()


@pytest.mark.parametrize("nightly", [False, True], ids=["by hand", "nightly"])
async def test_two_uploads_deleted_together_leave_no_file(
    api, db, stored, tokens, monkeypatch, nightly
):
    admin = tokens.user("admin")
    ids = await two_uploads(api, tokens, picture())
    for asset_id in ids:
        await to_trash(api, asset_id, admin)
    if nightly:
        await nightly_purge(db, *ids)
    else:
        # Both requests look for other holders at the same moment. Neither may
        # still find the other's record, or both would leave the files.
        both, delete_files = asyncio.Barrier(2), router.delete_asset_files

        async def together(*args):
            await both.wait()
            await delete_files(*args)
            await both.wait()

        monkeypatch.setattr(router, "delete_asset_files", together)
        async with asyncio.timeout(10):
            answers = await asyncio.gather(*(purge(api, i, admin) for i in ids))
        assert [r.status_code for r in answers] == [204, 204]
    assert stored.all() == set()
    assert await db.assets.count_documents({}) == 0


async def test_narrower_copies_go_with_the_upload_they_were_made_for(
    api, db, stored, tokens
):
    admin = tokens.user("admin")
    first, second = await two_uploads(api, tokens, picture(size=(1000, 500)))
    for asset_id in (first, second):
        assert (await api.get(f"/media/{asset_id}?variant=w640")).status_code == 200
    await to_trash(api, first, admin)
    await purge(api, first, admin)
    assert f"assets/images/w640/{first}.webp" not in stored.all()
    assert f"assets/images/w640/{second}.webp" in stored.all()


async def test_only_the_files_another_upload_holds_are_kept(api, db, stored, tokens):
    """Two uploads of a video share the original; each has its own conversion."""
    admin = tokens.user("admin")
    first, second = await two_uploads(api, tokens, mp4())
    converted = {}
    for asset_id in (first, second):
        path = stored.videos / "transcoded" / f"{asset_id}.mp4"
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(b"converted")
        converted[asset_id] = path
        await db.assets.update_one(
            {"_id": asset_id}, {"$set": {"transcoded_path": str(path)}}
        )
    await to_trash(api, first, admin)
    await purge(api, first, admin)
    assert not converted[first].exists()
    assert converted[second].exists()
    assert f"videos/videos/originals/{first}.mp4" not in stored.all()
    left = await db.assets.find_one({"_id": second})
    assert content(left["storage_path"]) == mp4()


async def test_content_that_is_only_in_the_trash_is_stored_anew(
    api, db, stored, tokens
):
    admin = tokens.user("admin")
    first = await uploaded(api, admin, pdf())
    await to_trash(api, first, admin)
    second = await uploaded(api, admin, pdf())
    await purge(api, first, admin)
    assert stored.all() == {f"assets/pdfs/originals/{second}.bin"}


async def test_the_nightly_purge_takes_only_what_was_trashed_a_week_ago(
    api, db, stored, tokens
):
    now = datetime.now(UTC)
    old = await add_asset(
        db, stored.assets, deleted_at=now - timedelta(days=7, hours=1)
    )
    recent = await add_asset(
        db, stored.assets, deleted_at=now - timedelta(days=6, hours=23)
    )
    live = await add_asset(db, stored.assets)
    for doc in (old, recent, live):
        await db.asset_refs.insert_one(
            {"asset_id": doc["_id"], "tutorial_id": "t", "block_id": "b"}
        )
    await asyncio.to_thread(purge_trash)
    left = {recent["_id"], live["_id"]}
    assert set(await db.assets.distinct("_id")) == left
    assert set(await db.asset_refs.distinct("asset_id")) == left
    assert {Path(f).stem for f in stored.all()} == left


@pytest.mark.parametrize("nightly", [False, True], ids=["by hand", "nightly"])
async def test_a_file_that_cannot_be_deleted_does_not_stop_the_others(
    api, db, stored, tokens, monkeypatch, nightly
):
    admin = tokens.user("admin")
    asset_id = await uploaded(api, admin, picture(), "a.png")
    doc = await db.assets.find_one({"_id": asset_id})
    await to_trash(api, asset_id, admin)
    delete = storage.delete

    def failing(ref):
        if ref == doc["storage_path"]:
            raise PermissionError(ref)
        delete(ref)

    monkeypatch.setattr(storage, "delete", failing)
    if nightly:
        await nightly_purge(db, asset_id)
    else:
        assert (await purge(api, asset_id, admin)).status_code == 204
    assert stored.all() == {f"assets/images/originals/{asset_id}.png"}
    assert await db.assets.count_documents({}) == 0


@pytest.mark.parametrize("nightly", [False, True], ids=["by hand", "nightly"])
async def test_a_record_with_no_files_can_be_deleted(api, db, stored, tokens, nightly):
    admin = tokens.user("admin")
    doc = await add_asset(
        db, stored.assets, storage_path=None, deleted_at=datetime.now(UTC)
    )
    if nightly:
        await nightly_purge(db, doc["_id"])
    else:
        assert (await purge(api, doc["_id"], admin)).status_code == 204
    assert await db.assets.count_documents({}) == 0


async def test_only_a_file_in_the_trash_can_be_deleted_for_good(
    api, db, stored, tokens
):
    admin = tokens.user("admin")
    doc = await add_asset(db, stored.assets)
    r = await purge(api, doc["_id"], admin)
    assert (r.status_code, r.json()["detail"]) == (
        400,
        "Asset must be trashed before permanent deletion",
    )
    assert content(doc["storage_path"])
    assert await db.assets.count_documents({}) == 1


# ---------------------------------------------------------------- videos still to be converted


@pytest.mark.parametrize("status", ["pending", "processing", "failed"])
async def test_a_second_upload_of_an_unconverted_video_is_converted_itself(
    api, db, stored, tokens, jobs, status
):
    """The first upload's job updates only the first record."""
    first = await uploaded(api, tokens.user("author"), mp4())
    await db.assets.update_one(
        {"_id": first}, {"$set": {"transcode_status": status, "transcode_progress": 40}}
    )
    jobs.clear()
    author = tokens.user("author")
    r = await api.post(
        ASSETS, files={"file": ("b.mp4", mp4(), "video/mp4")}, headers=author.headers
    )
    second = await db.assets.find_one({"_id": r.json()["asset_id"]})
    assert (r.json()["status"], r.json()["deduplicated"]) == ("pending", True)
    assert (second["transcode_status"], second["transcode_progress"]) == (
        "pending",
        None,
    )
    assert jobs == [(second["_id"], second["storage_path"], author.id)]


async def test_a_second_upload_of_a_converted_video_is_ready_at_once(
    api, db, tokens, jobs
):
    first = await uploaded(api, tokens.user("author"), mp4())
    ready = {
        "transcode_status": "ready",
        "transcode_progress": 100,
        "transcoded_path": "/videos/transcoded/first.mp4",
        "thumbnail_path": "/videos/thumbnails/first.jpg",
    }
    await db.assets.update_one({"_id": first}, {"$set": ready})
    jobs.clear()
    second = await uploaded(api, tokens.user("author"), mp4())
    doc = await db.assets.find_one({"_id": second})
    assert {k: doc[k] for k in ready} == ready
    assert jobs == []


# ---------------------------------------------------------------- the audit log


async def test_each_file_deleted_for_good_is_recorded(api, db, stored, tokens):
    """By hand with who did it, and by the nightly purge as the system's work
    (Data Schema 5.18). Neither says what the file was called."""
    admin = tokens.user("admin")
    by_hand, by_night = await two_uploads(api, tokens, picture())
    for asset_id in (by_hand, by_night):
        await to_trash(api, asset_id, admin)
    assert (await purge(api, by_hand, admin)).status_code == 204
    assert (await purge(api, by_hand, admin)).status_code == 404
    await nightly_purge(db, by_night)
    await nightly_purge(db, by_night)

    entries = await db.audit_log.find().sort("_id").to_list()
    for entry in entries:
        del entry["_id"], entry["at"]
    assert entries == [
        {
            "actor_id": ObjectId(admin.id),
            "actor_role": "admin",
            "action": "asset.purge",
            "target_type": "asset",
            "target_id": by_hand,
        },
        {
            "actor_id": None,
            "actor_role": "system",
            "action": "asset.purge",
            "target_type": "asset",
            "target_id": by_night,
        },
    ]
