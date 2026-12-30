"""What the API tests rely on (Test Strategy 4.1): the app starts on an empty
database of the test's own, with its indexes and seeds, and an empty Redis."""

import pytest
from pymongo.errors import DuplicateKeyError

from config import settings
from techlearn_common.testing import any_redis

pytestmark = pytest.mark.asyncio


async def test_the_app_is_healthy(api):
    r = await api.get("/api/v1/health")
    assert (r.status_code, r.json()["status"]) == (200, "ok"), r.text


@pytest.mark.parametrize("run", [1, 2])
async def test_each_test_starts_empty(api, db, run):
    assert db.name == settings.mongo_db_name and db.name.startswith("test_")
    assert await db.tutorials.count_documents({}) == 0
    async with any_redis() as redis:
        assert await redis.dbsize() == 0
        await redis.set("left", "behind")
    await db.tutorials.insert_one({"left": "behind"})


async def test_startup_created_the_indexes(api, db):
    track = await db.tracks.find_one({}, {"_id": 0, "slug": 1})
    with pytest.raises(DuplicateKeyError):
        await db.tracks.insert_one(track)


async def test_a_refresh_token_is_refused(api, tokens):
    author = tokens.user("author", type="refresh")
    r = await api.post(
        "/api/v1/tutorials", json={"title": "No"}, headers=author.headers
    )
    assert r.status_code == 401
