"""The collections' schemas in a real MongoDB (DATA_SCHEMA decision D-8), and
scripts/data/check_documents.py, which lists the documents that don't fit.

That what the services store does fit is checked at the end of every API test
(techlearn_common.testing)."""

import asyncio
import importlib.util
from datetime import UTC, datetime
from pathlib import Path

import pytest
from bson import ObjectId

from techlearn_common.schemas import COLLECTIONS, apply_schemas, misfits, validation

pytestmark = pytest.mark.asyncio

ROOT = Path(__file__).resolve().parents[4]
NOW = datetime(2026, 1, 1, tzinfo=UTC)
TRACK = {
    "name": "IoT",
    "slug": "iot",
    "color": "#1f8a5b",
    "description": "",
    "order": 1,
    "created_at": NOW,
    "updated_at": NOW,
}


def load(path: str):
    spec = importlib.util.spec_from_file_location("script", ROOT / path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def script():
    return load("scripts/data/check_documents.py")


async def options(db, name):
    async for collection in await db.list_collections(filter={"name": name}):
        return collection["options"]


async def test_the_service_gives_its_collections_their_schema(api, db):
    for name, collection in COLLECTIONS.items():
        mine = collection.owner == "tutorial-svc" and not collection.private
        assert (await options(db, name) or {}) == (validation(name) if mine else {})


async def test_mongodb_accepts_every_schema(db):
    for name in COLLECTIONS:
        await db.drop_collection(name)
        await db.create_collection(name, **validation(name))


async def test_an_older_collection_gets_its_schema(db):
    await db.drop_collection("tracks")
    await db.tracks.insert_one({"name": "from before"})
    await apply_schemas(db, "tutorial-svc")
    assert await options(db, "tracks") == validation("tracks")


async def test_a_document_that_does_not_fit_is_stored_all_the_same(db):
    """This release only warns: the previous one may still write such documents."""
    await db.tracks.insert_one({**TRACK, "slug": "odd", "order": "first"})
    assert await db.tracks.count_documents({"slug": "odd"}) == 1


async def test_the_script_names_the_fields_and_not_their_values(db, script, capsys):
    await db.tracks.delete_many({})
    good, bad = ObjectId(), ObjectId()
    odd = {"_id": bad, **TRACK, "slug": "odd", "order": "first"}
    del odd["color"]
    await db.tracks.insert_many([{"_id": good, **TRACK}, odd])
    await db.schema_migrations.insert_one({"_id": "0001"})
    assert await misfits(db, "tracks") == [
        {"_id": bad, "wrong": ["order"], "missing": ["color"]}
    ]

    before = [d async for d in db.tracks.find()]
    assert await script.check(db, limit=20) == 1
    printed = capsys.readouterr().out
    assert "tracks: 1 document to mend" in printed
    assert f"{bad}: wrong order; missing color" in printed
    assert "versions: no documents to mend" in printed
    assert "first" not in printed
    assert "without a schema: schema_migrations" in printed
    assert [d async for d in db.tracks.find()] == before

    await db.tracks.insert_one({**TRACK, "slug": "x", "order": None})
    assert await script.check(db, limit=1) == 2
    assert "and 1 more" in capsys.readouterr().out


async def test_the_sample_tutorials_fit(db):
    """The samples a new site gets (seed_tutorials.py). The other seeds run in
    the stack smoke test and before the browser tests, which end with the script."""
    made = load("seed_tutorials.py").build_all(NOW, str(ObjectId()))
    assert made
    await db.tutorials.insert_many([one["tutorial"] for one in made])
    await db.versions.insert_many([one["version"] for one in made])
    assert await misfits(db, "tutorials") == await misfits(db, "versions") == []


async def test_what_is_kept_of_a_deleted_account_fits(db):
    kept = {"full_name": "Ann", "deleted_at": NOW}
    person = {**kept, "email": "ann@example.com"}
    await db.users.insert_many([kept, {"full_name": "Bob"}, person])
    assert [found["missing"][0] for found in await misfits(db, "users")] == ["username"]


async def test_the_script_ends_with_1_when_there_is_something_to_mend(
    db, script, monkeypatch, capsys
):
    async def found(limit):
        return limit

    monkeypatch.setattr(script, "run", found)
    assert await asyncio.to_thread(script.main, ["--limit", "3"]) == 1
    assert await asyncio.to_thread(script.main, ["--limit", "0"]) == 0
    assert "Every document fits." in capsys.readouterr().out
