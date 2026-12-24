"""What a start writes to the database (Data Schema 5.12, 5.13 and 13.6), with
a real MongoDB.

Every uvicorn worker seeds at start-up, so the seeders race: here many at the
same moment, and one overtaking another at every step (`overtake`)."""

import asyncio
import json
from pathlib import Path

import pytest
import pytest_asyncio
from pymongo.errors import BulkWriteError, DuplicateKeyError

from config import settings
from db import mongodb, redis
from main import app
from services.seeder import _PAIRING_SEED, _default_banners, seed_defaults

pytestmark = pytest.mark.asyncio

PAIRS = sorted((*sorted([a, b]), score) for a, b, score in _PAIRING_SEED)
OLD_URL = "/assets/images/optimized/3f0c2d9e-aaaa-4bbb-8ccc-123456789abc.webp"
NEW_URL = "/media/3f0c2d9e-aaaa-4bbb-8ccc-123456789abc"


async def test_seeded_pairs_name_only_fonts_authors_can_choose():
    contract = Path(__file__).parents[4] / "tests/contracts/theme.json"
    offered = json.loads(contract.read_text("utf-8"))["tutorial_fonts"]
    assert {font for a, b, _ in _PAIRING_SEED for font in (a, b)} <= set(offered)


@pytest_asyncio.fixture
async def empty(db):
    """The database of a first start: `api` has started the service, so what
    that wrote is dropped."""
    await db.client.drop_database(db.name)
    return db


async def contents(db) -> dict:
    return {
        "settings": await db.platform_settings.find().to_list(),
        "pairs": await db.font_pairings.find().sort("_id").to_list(),
        "indexes": await db.font_pairings.index_information(),
    }


async def assert_one_copy(db) -> None:
    found = await contents(db)
    assert [d["_id"] for d in found["settings"]] == ["platform"]
    assert found["settings"][0]["banners"] == _default_banners()
    pairs = sorted((d["font_a"], d["font_b"], d["score"]) for d in found["pairs"])
    assert pairs == PAIRS


def banners_with(url: str) -> list[dict]:
    first, *others = _default_banners()
    return [{**first, "media_url": url}, *others]


# ---------------------------------------------------------------- the first start


async def test_the_first_start_leaves_one_copy_of_everything(db):
    await assert_one_copy(db)
    doc = await db.platform_settings.find_one()
    assert (doc["site_name"], doc["site_description"], doc["updated_by"]) == (
        settings.site_name,
        settings.site_description,
        None,
    )
    assert doc["open_registration"] is settings.open_registration
    assert doc["video_max_upload_mb"] == settings.video_max_upload_mb
    index = (await db.font_pairings.index_information())["font_a_1_font_b_1"]
    assert index["unique"] is True


async def test_no_pair_is_listed_twice_in_the_seed():
    # A second copy would be dropped in silence, as another worker's is.
    assert len({pair[:2] for pair in PAIRS}) == len(PAIRS)


# ---------------------------------------------------------------- workers racing


async def test_many_workers_at_the_same_moment_leave_one_copy_and_no_error(empty):
    for _ in range(10):
        await asyncio.gather(*(seed_defaults() for _ in range(8)))
        await assert_one_copy(empty)
        await empty.client.drop_database(empty.name)


async def test_a_worker_overtaken_at_any_step_leaves_one_copy(empty, overtake):
    at = 0
    while await overtake(seed_defaults, seed_defaults, at):
        await assert_one_copy(empty)
        await empty.client.drop_database(empty.name)
        at += 1
    assert at == 5  # find, insert, index, count, insert


async def test_workers_racing_to_update_old_banners_agree(empty, overtake):
    at = 0
    while True:
        await empty.platform_settings.replace_one(
            {}, {"_id": "platform", "banners": banners_with(OLD_URL)}, upsert=True
        )
        if not await overtake(seed_defaults, seed_defaults, at):
            break
        doc = await empty.platform_settings.find_one()
        assert doc["banners"] == banners_with(NEW_URL)
        at += 1
    assert at >= 2


@pytest.mark.parametrize("before", [{}, {"banners": banners_with(OLD_URL)}])
async def test_banners_saved_while_a_worker_starts_are_kept(empty, overtake, before):
    """One worker already answers requests while the other still starts."""
    saved = [{**b, "title": "Saved by an admin"} for b in _default_banners()]
    await empty.platform_settings.insert_one({"_id": "platform", **before})

    async def an_admin_saves():
        await empty.platform_settings.update_one({}, {"$set": {"banners": saved}})

    assert await overtake(seed_defaults, an_admin_saves, 1)  # read, then this
    assert (await empty.platform_settings.find_one())["banners"] == saved


# ---------------------------------------------------------------- later starts


async def test_a_second_start_changes_nothing(db, monkeypatch):
    before = await contents(db)
    # The environment's values are for the first start only.
    monkeypatch.setattr(settings, "site_name", "Another name")
    await seed_defaults()
    assert await contents(db) == before


async def test_what_an_admin_changed_or_removed_stays_so(db):
    pairs = await db.font_pairings.find().to_list()
    await db.font_pairings.delete_one({"_id": pairs[0]["_id"]})
    await db.font_pairings.update_one({"_id": pairs[1]["_id"]}, {"$set": {"score": 1}})
    await db.platform_settings.update_one(
        {},
        {"$set": {"site_name": "Ohm", "theme.surface": "#000000", "banners.0.tag": ""}},
    )
    before = await contents(db)
    await seed_defaults()
    assert await contents(db) == before


async def test_the_pairs_come_back_once_all_are_removed(db):
    """Data Schema 5.13: seeded whenever the collection is empty."""
    await db.font_pairings.delete_many({})
    await seed_defaults()
    await assert_one_copy(db)


async def test_settings_from_before_the_fixed_id_are_not_joined_by_a_second(empty):
    await empty.platform_settings.insert_one({"site_name": "Old", "banners": []})
    await seed_defaults()
    docs = await empty.platform_settings.find().to_list()
    assert [(d["site_name"], d["banners"]) for d in docs] == [("Old", [])]


async def test_settings_without_banners_get_the_default_ones(empty):
    await empty.platform_settings.insert_one({"_id": "platform", "site_name": "Old"})
    await seed_defaults()
    doc = await empty.platform_settings.find_one()
    assert doc == {
        "_id": "platform",
        "site_name": "Old",
        "banners": _default_banners(),
    }


async def test_old_banner_addresses_are_rewritten_and_the_others_kept(empty):
    banners = [
        {"id": "1", "media_url": OLD_URL, "title": "Kept"},
        {"id": "2", "media_url": "/media/abc"},
        {"id": "3", "media_url": "https://example.com/a.webp"},
        {"id": "4", "media_url": None},
        {"id": "5"},
    ]
    await empty.platform_settings.insert_one({"_id": "platform", "banners": banners})
    await seed_defaults()
    doc = await empty.platform_settings.find_one()
    assert doc["banners"] == [{**banners[0], "media_url": NEW_URL}, *banners[1:]]


async def test_a_start_shows_rewritten_banners_at_once(api, db):
    """The old addresses may still be cached from before the restart."""
    await db.platform_settings.update_one(
        {}, {"$set": {"banners": banners_with(OLD_URL)}}
    )
    await redis.get_redis().delete("cache:banners")
    old = (await api.get("/api/v1/settings/banners")).json()  # and now cached
    assert old[0]["media_url"] == OLD_URL

    await mongodb.disconnect()
    await redis.disconnect()
    async with app.router.lifespan_context(app):  # the next start
        new = (await api.get("/api/v1/settings/banners")).json()
    assert new[0]["media_url"] == NEW_URL


# ---------------------------------------------------------------- a start that stopped half-way


async def test_a_start_that_stopped_after_the_settings_is_finished(empty):
    await empty.platform_settings.insert_one({"_id": "platform", "banners": []})
    await empty.font_pairings.create_index([("font_a", 1), ("font_b", 1)], unique=True)
    await seed_defaults()
    assert len((await contents(empty))["pairs"]) == len(PAIRS)


async def test_pairs_seeded_in_part_are_left_as_they_are(empty):
    """Missing pairs can't be told from ones an admin removed, so nothing is
    added to a collection that holds any (Data Schema 13.6)."""
    a, b, score = PAIRS[0]
    await empty.font_pairings.insert_one({"font_a": a, "font_b": b, "score": score})
    await seed_defaults()
    assert len((await contents(empty))["pairs"]) == 1


# ---------------------------------------------------------------- data in the way


async def test_pairs_added_meanwhile_are_kept_and_the_rest_seeded(empty, overtake):
    a, b, _ = PAIRS[0]

    async def one_pair():
        await empty.font_pairings.insert_one({"font_a": a, "font_b": b, "score": 1})

    assert await overtake(seed_defaults, one_pair, 4)  # counted none, then this
    found = (await contents(empty))["pairs"]
    assert len(found) == len(PAIRS)
    assert [p["score"] for p in found if (p["font_a"], p["font_b"]) == (a, b)] == [1]


async def test_the_index_is_made_on_a_collection_that_holds_pairs(empty):
    await empty.font_pairings.insert_one({"font_a": "A", "font_b": "B", "score": 1})
    await seed_defaults()
    assert "font_a_1_font_b_1" in (await contents(empty))["indexes"]


async def test_a_pair_stored_twice_stops_the_start_and_loses_nothing(empty):
    """Which copy to keep is for a person to say."""
    twice = [{"font_a": "A", "font_b": "B", "score": score} for score in (1, 2)]
    await empty.font_pairings.insert_many(twice)
    with pytest.raises(DuplicateKeyError):
        await seed_defaults()
    assert (await contents(empty))["pairs"] == twice

    await empty.font_pairings.delete_one({"score": 2})
    await seed_defaults()
    assert "font_a_1_font_b_1" in (await contents(empty))["indexes"]


async def test_an_error_other_than_a_duplicate_stops_the_start(empty, overtake):
    await empty.create_collection("font_pairings", validator={"score": {"$ne": 92}})
    a, b, score = next(p for p in PAIRS if p[2] != 92)

    async def one_pair():
        await empty.font_pairings.insert_one({"font_a": a, "font_b": b, "score": score})

    with pytest.raises(BulkWriteError) as failed:
        await overtake(seed_defaults, one_pair, 4)
    codes = {e["code"] for e in failed.value.details["writeErrors"]}
    assert codes == {11000, 121}  # a duplicate, and refused by the validator


async def test_a_write_the_database_did_not_confirm_stops_the_start(empty, monkeypatch):
    from pymongo.asynchronous.collection import AsyncCollection

    async def unconfirmed(self, docs, ordered=True):
        raise BulkWriteError({"writeErrors": [], "writeConcernErrors": [{"code": 64}]})

    monkeypatch.setattr(AsyncCollection, "insert_many", unconfirmed)
    with pytest.raises(BulkWriteError):
        await seed_defaults()
