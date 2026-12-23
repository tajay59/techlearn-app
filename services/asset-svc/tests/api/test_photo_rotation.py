"""scripts/migrations/0003-photo-rotation.py turns the copies of photos that were
uploaded before copies followed the EXIF rotation, with a real MongoDB."""

import importlib.util
from pathlib import Path

import pytest
from pymongo import MongoClient
from samples import assert_upright, content, opened, photo, picture, remove, uploaded

from config import settings

pytestmark = pytest.mark.asyncio

MIGRATION = (
    Path(__file__).resolve().parents[4]
    / "scripts"
    / "migrations"
    / "0003-photo-rotation.py"
)
COPIES = ("optimized_path", "thumbnail_path")


@pytest.fixture
def migrate(db):
    spec = importlib.util.spec_from_file_location("photo_rotation", MIGRATION)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    def run(apply: bool = True) -> dict[str, int]:
        with MongoClient(settings.mongo_uri) as client:
            found = module.turn_photos(client[settings.mongo_db_name], apply)
        return {k: len(v) for k, v in found.items()}

    return run


@pytest.fixture
def before(monkeypatch):
    """Uploads as they were: the rotation is dropped and not applied."""
    with monkeypatch.context() as patch:
        patch.setattr("services.asset_service._upright", lambda img: img)
        yield patch


async def every(db) -> list[dict]:
    return await db.assets.find().sort("_id", 1).to_list(length=None)


@pytest.mark.parametrize("mark", range(2, 9))
async def test_an_old_photo_is_turned_once(
    api, db, stored, tokens, before, migrate, mark
):
    author = tokens.user("author")
    data = photo(mark)
    asset_id = await uploaded(api, author, data)
    await uploaded(api, author, data)  # shares the first one's copies
    assert (await api.get(f"/media/{asset_id}?variant=w640")).status_code == 200
    before.undo()
    old, files = (
        await every(db),
        {
            f: content(f)
            for d in await every(db)
            for f in (d["storage_path"], *(d[c] for c in COPIES))
        },
    )

    assert migrate(apply=False) == {"turned": 1, "upright": 0, "skipped": 0}
    assert await every(db) == old
    assert {f: content(f) for f in files} == files

    assert migrate() == {"turned": 1, "upright": 0, "skipped": 0}
    new = await every(db)
    changed = {"image_width", "image_height", "optimized_size_bytes", "sized_paths"}
    for was, now in zip(old, new, strict=True):
        assert (now["image_width"], now["image_height"]) == (96, 48)
        assert now["optimized_size_bytes"] == len(content(now["optimized_path"]))
        assert "sized_paths" not in now
        assert content(now["storage_path"]) == data
        for copy in COPIES:
            assert_upright(opened(content(now[copy])))
        assert {k: v for k, v in was.items() if k not in changed} == {
            k: v for k, v in now.items() if k not in changed
        }
    assert not [f for f in stored.all() if f.endswith(".part") or "w640" in f]
    r = await api.get(f"/media/{asset_id}?variant=w640")
    assert_upright(opened(r.content))

    assert migrate() == {"turned": 0, "upright": 1, "skipped": 0}
    # Stopped half way through: the copies are new, the sizes not written yet.
    await db.assets.update_many({}, {"$set": {"optimized_size_bytes": 1}})
    assert migrate() == {"turned": 1, "upright": 0, "skipped": 0}


async def test_everything_else_stays_as_it_is(api, db, stored, tokens, migrate):
    author = tokens.user("author")
    await uploaded(api, author, picture())
    await uploaded(api, author, photo(1))
    await uploaded(api, author, photo(6))  # upright from the start
    lost = await uploaded(api, author, photo(8))
    doc = await db.assets.find_one({"_id": lost})
    remove(doc["storage_path"])
    await db.assets.insert_one({"_id": "video", "asset_type": "video"})
    docs = await every(db)
    files = {f: (stored.assets.parent / f).read_bytes() for f in stored.all()}
    assert migrate() == {"turned": 0, "upright": 1, "skipped": 0}
    assert await every(db) == docs
    assert {f: (stored.assets.parent / f).read_bytes() for f in stored.all()} == files


async def test_a_photo_that_cannot_be_read_is_named_and_left(
    api, db, tokens, before, migrate, monkeypatch
):
    asset_id = await uploaded(api, tokens.user("author"), photo(6))
    before.undo()
    monkeypatch.setattr("services.asset_service.MAX_PIXELS_JPEG", 10)
    old = await every(db)
    assert migrate() == {"turned": 0, "upright": 0, "skipped": 1}
    assert await every(db) == old
    assert (await db.assets.find_one({"_id": asset_id}))["image_width"] == 48
