"""One editor at a time (ADR-0007, PRD BLD-9), with a real MongoDB and Redis.

Time isn't waited for: a test that needs a clock moves the lock's time to live
in Redis, which is what the clock would do. A test that carries out all of a
catalogued case names it (docs/testing/cases/builder.md)."""

import asyncio

import pytest
from bson import ObjectId

from db.redis import get_redis
from routers.locks import LOCK_PREFIX, LOCK_TTL
from techlearn_common.testing import any_redis

pytestmark = pytest.mark.asyncio

TUTORIALS = "/api/v1/tutorials"


async def create(api, author) -> str:
    r = await api.post(TUTORIALS, json={"title": "Ohm's law"}, headers=author.headers)
    assert r.status_code == 201, r.text
    return r.json()["id"]


async def acquire(api, tutorial_id: str, user):
    return await api.post(
        f"{TUTORIALS}/{tutorial_id}/lock/acquire", headers=user.headers
    )


async def heartbeat(api, tutorial_id: str, user):
    return await api.put(
        f"{TUTORIALS}/{tutorial_id}/lock/heartbeat", headers=user.headers
    )


async def release(api, tutorial_id: str, user):
    return await api.delete(
        f"{TUTORIALS}/{tutorial_id}/lock/release", headers=user.headers
    )


async def state(api, tutorial_id: str, user) -> dict:
    r = await api.get(f"{TUTORIALS}/{tutorial_id}/lock", headers=user.headers)
    assert r.status_code == 200, r.text
    return r.json()


async def minutes_pass(tutorial_id: str, minutes: int) -> None:
    key = f"{LOCK_PREFIX}{tutorial_id}"
    async with any_redis() as redis:
        left = await redis.ttl(key) - minutes * 60
        if left > 0:
            await redis.expire(key, left)
        else:
            await redis.delete(key)


async def test_a_second_editor_is_told_who_holds_the_lock_and_since_when(
    api, db, tokens
):
    author, editor = tokens.user("author"), tokens.user("editor")
    await db.users.insert_one(
        {"_id": ObjectId(author.id), "username": "ann", "full_name": "Ann Ohm"}
    )
    tutorial_id = await create(api, author)
    assert await state(api, tutorial_id, editor) == {"locked": False}

    r = await acquire(api, tutorial_id, author)
    assert (r.status_code, r.json()) == (200, {"locked": True})

    seen = await state(api, tutorial_id, editor)
    assert (seen["locked"], seen["locked_by"]) == (True, "Ann Ohm")
    r = await acquire(api, tutorial_id, editor)
    problem = r.json()
    assert (r.status_code, problem["type"].rsplit("/")[-1]) == (423, "tutorial-locked")
    assert problem["detail"] == "Ann Ohm is editing this tutorial."
    assert {k: problem[k] for k in ("locked_by", "locked_by_id", "since")} == {
        "locked_by": "Ann Ohm",
        "locked_by_id": author.id,
        "since": seen["since"],
    }


@pytest.mark.parametrize(
    ("account", "shown"),
    [({"username": "ann"}, "ann"), (None, "their id")],
)
async def test_a_holder_without_a_full_name_is_still_named(
    api, db, tokens, account, shown
):
    author = tokens.user("author")
    if account:
        await db.users.insert_one({"_id": ObjectId(author.id), **account})
    tutorial_id = await create(api, author)
    await acquire(api, tutorial_id, author)
    expected = author.id if shown == "their id" else shown
    assert (await state(api, tutorial_id, author))["locked_by"] == expected


async def test_of_two_editors_at_the_same_moment_one_gets_the_lock(api, tokens):
    one, two = tokens.user("editor"), tokens.user("editor")
    tutorial_id = await create(api, one)
    answers = await asyncio.gather(
        acquire(api, tutorial_id, one), acquire(api, tutorial_id, two)
    )
    assert sorted(r.status_code for r in answers) == [200, 423]
    winner = one if answers[0].status_code == 200 else two
    loser = next(r for r in answers if r.status_code == 423)
    assert loser.json()["locked_by_id"] == winner.id


async def test_a_lock_that_ends_while_another_editor_asks_goes_to_them(api, tokens):
    """It expires between the two Redis calls: refused, then gone."""
    import main

    author, editor = tokens.user("author"), tokens.user("editor")
    tutorial_id = await create(api, author)
    await acquire(api, tutorial_id, author)

    class EndsBeforeTheRead:
        def __getattr__(self, name):
            return getattr(get_redis(), name)

        async def get(self, key):
            await get_redis().delete(key)
            return await get_redis().get(key)

    main.app.dependency_overrides[get_redis] = EndsBeforeTheRead
    try:
        r = await acquire(api, tutorial_id, editor)
    finally:
        del main.app.dependency_overrides[get_redis]
    assert (r.status_code, r.json()) == (200, {"locked": True})
    r = await heartbeat(api, tutorial_id, editor)
    assert r.status_code == 200


async def test_the_lock_lasts_while_the_builder_renews_it(api, tokens):
    """TC-BLD-22"""
    author, editor = tokens.user("author"), tokens.user("editor")
    tutorial_id = await create(api, author)
    await acquire(api, tutorial_id, author)
    for _ in range(4):  # 20 minutes, renewed every 5
        await minutes_pass(tutorial_id, 5)
        r = await heartbeat(api, tutorial_id, author)
        assert (r.status_code, r.json()) == (200, {"extended": True})
    async with any_redis() as redis:
        left = await redis.ttl(f"{LOCK_PREFIX}{tutorial_id}")
    assert LOCK_TTL - 5 <= left <= LOCK_TTL == 600
    assert (await acquire(api, tutorial_id, editor)).status_code == 423


async def test_a_lock_left_behind_expires_after_ten_minutes(api, tokens):
    """TC-BLD-24"""
    author, editor = tokens.user("author"), tokens.user("editor")
    tutorial_id = await create(api, author)
    await acquire(api, tutorial_id, author)
    await minutes_pass(tutorial_id, 9)
    assert (await acquire(api, tutorial_id, editor)).status_code == 423
    await minutes_pass(tutorial_id, 1)
    assert (await acquire(api, tutorial_id, editor)).status_code == 200
    # The first browser comes back: it no longer has the lock.
    assert (await heartbeat(api, tutorial_id, author)).status_code == 403


async def test_only_the_holder_renews_or_releases(api, tokens):
    author, editor, admin = (
        tokens.user("author"),
        tokens.user("editor"),
        tokens.user("admin"),
    )
    tutorial_id = await create(api, author)
    r = await heartbeat(api, tutorial_id, author)
    assert (r.status_code, r.json()["detail"]) == (404, "Lock not found")
    assert (await release(api, tutorial_id, author)).status_code == 204

    await acquire(api, tutorial_id, author)
    for other in (editor, admin):
        for ask in (heartbeat, release):
            r = await ask(api, tutorial_id, other)
            assert (r.status_code, r.json()["detail"]) == (
                403,
                "You do not hold this lock",
            )
    assert (await state(api, tutorial_id, author))["locked"]

    assert (await release(api, tutorial_id, author)).status_code == 204
    assert (await acquire(api, tutorial_id, editor)).status_code == 200


async def test_only_those_who_may_edit_take_the_lock(api, tokens):
    author = tokens.user("author")
    tutorial_id = await create(api, author)
    for role in ("author", "viewer", "student"):
        r = await acquire(api, tutorial_id, tokens.user(role))
        assert r.status_code == 403, role
    # Someone who was the author, and no longer has the role.
    r = await acquire(api, tutorial_id, tokens.user("student", sub=author.id))
    assert r.status_code == 403
    assert await state(api, tutorial_id, author) == {"locked": False}
    for unknown in (str(ObjectId()), "not-an-id"):
        assert (await acquire(api, unknown, author)).status_code == 404


async def test_an_admin_sees_every_lock_and_ends_one(api, tokens):
    author, admin = tokens.user("author"), tokens.user("admin")
    kept, ended = await create(api, author), await create(api, author)
    for tutorial_id in (kept, ended):
        await acquire(api, tutorial_id, author)

    for role in ("editor", "author", "student"):
        headers = tokens.user(role).headers
        r = await api.get(f"{TUTORIALS}/admin/locks", headers=headers)
        assert r.status_code == 403, role
        r = await api.delete(f"{TUTORIALS}/admin/locks/{ended}", headers=headers)
        assert r.status_code == 403, role

    r = await api.get(f"{TUTORIALS}/admin/locks", headers=admin.headers)
    assert {(k["tutorial_id"], k["locked_by_id"]) for k in r.json()} == {
        (kept, author.id),
        (ended, author.id),
    }
    r = await api.delete(f"{TUTORIALS}/admin/locks/{ended}", headers=admin.headers)
    assert r.status_code == 204
    r = await api.get(f"{TUTORIALS}/admin/locks", headers=admin.headers)
    assert [k["tutorial_id"] for k in r.json()] == [kept]
    assert (await acquire(api, ended, admin)).status_code == 200
