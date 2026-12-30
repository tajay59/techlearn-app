"""Voting in a published tutorial's polls (PRD LRN-5, LRN-6; DATA_SCHEMA 5.19),
with a real MongoDB and Redis."""

import asyncio
from datetime import UTC, datetime

import pytest
import pytest_asyncio
from bson import ObjectId
from redis.exceptions import ConnectionError as RedisDown

from db.redis import get_cache
from kafka.consumer import _dispatch
from techlearn_common.testing import any_redis, empty_redis

pytestmark = pytest.mark.asyncio

ONE = {"options": ["Yes", "No"], "results_visibility": "voters"}
MANY = {"options": ["A", "B", "C"], "multiple": True, "results_visibility": "everyone"}
SILENT = {"options": ["Yes", "No"], "results_visibility": "nobody"}


def poll(block_id, props):
    return {"id": block_id, "type": "poll", "props": props, "children": []}


async def publish(db, tutorial_id, *blocks):
    tree = {"schema_version": "1.8", "layout": list(blocks)}
    made = await db.versions.insert_one({"tutorial_id": tutorial_id, "page_tree": tree})
    await db.tutorials.update_one(
        {"_id": tutorial_id},
        {"$set": {"status": "published", "published_version_id": made.inserted_id}},
        upsert=True,
    )
    await empty_redis()


@pytest_asyncio.fixture
async def tutorial(db):
    """One poll of each kind, the last inside a section."""
    _id = ObjectId()
    inner = {"id": "s", "type": "columns", "children": [poll("silent", SILENT)]}
    await publish(db, _id, poll("one", ONE), poll("many", MANY), inner)
    return _id


@pytest_asyncio.fixture
async def reader(db, tokens):
    """Makes readers with an account."""

    async def make():
        user = tokens.user("viewer")
        await db.users.insert_one({"_id": ObjectId(user.id), "role": "viewer"})
        return user

    return make


@pytest.fixture
def vote(api, tutorial):
    async def send(user, block, *options):
        url = f"/api/v1/tutorials/{tutorial}/polls/{block}/votes"
        body = {"option_ids": list(options)}
        return await api.post(url, json=body, headers=user.headers if user else {})

    return send


@pytest.fixture
def look(api, tutorial):
    async def get(user, block):
        r = await api.get(
            f"/api/v1/tutorials/{tutorial}/polls/{block}",
            headers=user.headers if user else {},
        )
        assert r.status_code == 200, r.text
        return r.json()

    return get


def totals(voters, **votes):
    options = [{"option_id": i, "votes": n} for i, n in votes.items()]
    return {"voters": voters, "options": options}


async def test_a_vote_is_kept_and_counted(db, reader, vote, look, tutorial):
    first, second = await reader(), await reader()
    assert await look(first, "one") == {"my_vote": None, "results": None}

    r = await vote(first, "one", "o1")
    assert r.status_code == 201, r.text
    # Counted before the vote and cached since, yet the vote is in it.
    assert r.json() == {"my_vote": ["o1"], "results": totals(1, o1=1, o2=0)}
    assert await look(first, "one") == r.json()

    await vote(second, "one", "o2")
    await empty_redis()  # the 30 seconds are over
    assert (await look(first, "one"))["results"] == totals(2, o1=1, o2=1)
    stored = await db.poll_votes.find_one({"user_id": ObjectId(first.id)})
    assert stored["tutorial_id"] == tutorial and stored["block_id"] == "one"


async def test_the_first_vote_is_final(db, reader, vote, look):
    user = await reader()
    await vote(user, "one", "o1")
    again = await vote(user, "one", "o2")
    assert again.status_code == 409
    assert again.json()["detail"] == "You have already voted in this poll"
    assert (await look(user, "one"))["my_vote"] == ["o1"]

    other = await reader()
    answers = await asyncio.gather(*(vote(other, "one", "o1") for _ in range(5)))
    assert sorted(r.status_code for r in answers) == [201, 409, 409, 409, 409]
    assert await db.poll_votes.count_documents({}) == 2


async def test_several_options_where_the_poll_allows_it(reader, vote):
    user = await reader()
    r = await vote(user, "many", "o1", "o3", "o1")
    assert r.json() == {"my_vote": ["o1", "o3"], "results": totals(1, o1=1, o2=0, o3=1)}


async def test_the_author_decides_who_sees_the_results(reader, vote, look):
    voter, other = await reader(), await reader()
    for block in ("one", "many", "silent"):
        assert (await vote(voter, block, "o1")).status_code == 201
    await empty_redis()
    seen = {
        block: [
            (await look(who, block))["results"] is not None
            for who in (voter, other, None)
        ]
        for block in ("one", "many", "silent")
    }
    assert seen == {
        "one": [True, False, False],
        "many": [True, True, True],
        "silent": [False, False, False],
    }
    assert (await look(voter, "silent"))["my_vote"] == ["o1"]


async def test_only_a_signed_in_reader_votes(api, db, vote, tutorial):
    assert (await vote(None, "one", "o1")).status_code == 401
    r = await api.get(
        f"/api/v1/tutorials/{tutorial}/polls/one",
        headers={"Authorization": "Bearer expired"},
    )
    assert r.status_code == 401  # not as if signed out: the page gets a new token
    assert await db.poll_votes.count_documents({}) == 0


@pytest.mark.parametrize(
    ("block", "options", "status"),
    [
        ("one", ["o9"], 422),
        ("one", ["o1", "o2"], 422),
        ("one", [], 422),
        ("s", ["o1"], 404),
        ("nowhere", ["o1"], 404),
        ("not plain", ["o1"], 422),
    ],
)
async def test_a_vote_must_fit_the_poll(db, reader, vote, block, options, status):
    assert (await vote(await reader(), block, *options)).status_code == status
    assert await db.poll_votes.count_documents({}) == 0


async def test_only_published_polls_exist(api, db, reader, vote, tutorial):
    await db.tutorials.update_one({"_id": tutorial}, {"$set": {"status": "archived"}})
    assert (await vote(await reader(), "one", "o1")).status_code == 404
    r = await api.get(f"/api/v1/tutorials/{tutorial}/polls/one")
    assert r.status_code == 404


async def test_votes_survive_an_edit_of_the_poll(db, reader, vote, look, tutorial):
    stays, leaves = await reader(), await reader()
    await vote(stays, "one", "o2")
    await vote(leaves, "one", "o1")
    choices = [{"id": "o2", "text": "Never"}, {"id": "n1", "text": "Often"}]
    edited = {**ONE, "options": ["Never", "Often"], "choices": choices}
    await publish(db, tutorial, poll("one", edited))

    assert await look(stays, "one") == {
        "my_vote": ["o2"],
        "results": totals(1, o2=1, n1=0),
    }
    # The option this reader chose is gone. The vote isn't shown, and stays final.
    assert await look(leaves, "one") == {
        "my_vote": [],
        "results": totals(1, o2=1, n1=0),
    }
    assert (await vote(leaves, "one", "n1")).status_code == 409


@pytest.mark.parametrize("gone", ["users", "tutorials"])
async def test_a_vote_does_not_outlive_its_tutorial_or_account(
    db, reader, vote, monkeypatch, gone
):
    """The tutorial, or the account, is deleted while the vote is on its way."""
    from utils import polls

    user = await reader()
    found = polls.find_poll

    async def then_deleted(*args):
        props = await found(*args)
        await db[gone].delete_many({})
        return props

    monkeypatch.setattr(polls, "find_poll", then_deleted)
    expected = {"users": 401, "tutorials": 404}[gone]
    assert (await vote(user, "one", "o1")).status_code == expected
    assert await db.poll_votes.count_documents({}) == 0


async def test_a_tutorial_unpublished_just_after_the_vote(
    db, reader, vote, monkeypatch
):
    from utils import polls

    async def unpublished(*_):
        return None

    monkeypatch.setattr(polls, "results", unpublished)
    assert (await vote(await reader(), "one", "o1")).status_code == 404
    assert await db.poll_votes.count_documents({}) == 1  # it counts once it is back


async def test_votes_go_with_the_tutorial_and_with_the_account(
    api, db, reader, tokens, vote, tutorial
):
    one, two = await reader(), await reader()
    await vote(one, "one", "o1")
    await vote(two, "one", "o1")
    await _dispatch("user.deleted", {"user_id": one.id})
    assert [v["user_id"] async for v in db.poll_votes.find()] == [ObjectId(two.id)]

    await db.tutorials.update_one({"_id": tutorial}, {"$set": {"status": "archived"}})
    r = await api.delete(
        f"/api/v1/tutorials/{tutorial}", headers=tokens.user("admin").headers
    )
    assert r.status_code == 204
    assert await db.poll_votes.count_documents({}) == 0


async def test_without_the_cache_the_votes_are_counted_each_time(
    api, reader, vote, look, monkeypatch
):
    async def down(*_, **__):
        raise RedisDown("gone")

    monkeypatch.setattr(get_cache(), "get", down)
    monkeypatch.setattr(get_cache(), "set", down)
    user = await reader()
    assert (await vote(user, "one", "o1")).json()["results"] == totals(1, o1=1, o2=0)
    assert (await look(user, "one"))["results"] == totals(1, o1=1, o2=0)


async def test_a_vote_from_before_the_count_is_not_added_twice(
    db, reader, look, tutorial
):
    user = await reader()
    await db.poll_votes.insert_one(
        {
            "tutorial_id": tutorial,
            "block_id": "one",
            "user_id": ObjectId(user.id),
            "option_ids": ["o1"],
            "created_at": datetime(2026, 1, 1, tzinfo=UTC),
        }
    )
    for _ in range(2):  # counted, then from the cache
        assert (await look(user, "one"))["results"] == totals(1, o1=1, o2=0)


async def test_a_vote_for_an_option_added_since_the_count(
    db, reader, vote, look, tutorial
):
    user = await reader()
    await look(user, "one")  # counted, and cached for 30 seconds
    async with any_redis() as redis:
        [key] = await redis.keys("poll:*")
    earlier = await get_cache().get(key)
    assert earlier
    await publish(db, tutorial, poll("one", {**ONE, "options": ["Yes", "No", "Both"]}))
    await get_cache().set(key, earlier)

    r = await vote(user, "one", "o3")
    assert r.json() == {"my_vote": ["o3"], "results": totals(1, o1=0, o2=0, o3=1)}
