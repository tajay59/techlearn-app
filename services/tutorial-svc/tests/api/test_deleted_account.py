"""Deleting an account removes the person's progress and notifications and
leaves their tutorials to readers (DATA_SCHEMA 13.3, D-2), and nothing that
happens afterwards brings any of it back, with a real MongoDB and Redis."""

from datetime import UTC, datetime

import pytest
from bson import ObjectId

pytestmark = pytest.mark.asyncio


async def account(db, user, role="student"):
    await db.users.insert_one(
        {
            "_id": ObjectId(user.id),
            "username": user.id,
            "email": f"{user.id}@x.test",
            "role": role,
            "is_active": True,
        }
    )
    return user


async def tutorial(db, author_id: str, status: str) -> str:
    result = await db.tutorials.insert_one(
        {
            "title": "Ohm's law",
            "slug": str(ObjectId()),
            "author_id": author_id,
            "status": status,
        }
    )
    return str(result.inserted_id)


async def left(db, user) -> dict[str, int]:
    either = {"user_id": {"$in": [user.id, ObjectId(user.id)]}}
    return {
        name: await db[name].count_documents(either)
        for name in ("progress", "notifications")
    }


@pytest.fixture
def dispatch(db, monkeypatch):
    """kafka/consumer.py on the test database, sending to nobody."""
    import kafka.consumer as consumer

    async def send(*_args):
        return None

    monkeypatch.setattr(consumer, "get_db", lambda: db)
    monkeypatch.setattr(consumer, "send_to_role", send)
    monkeypatch.setattr(consumer, "send_to_user", send)
    return consumer._dispatch


async def test_only_the_persons_own_records_go(api, db, tokens, dispatch):
    gone = await account(db, tokens.user("author"), "author")
    other = await account(db, tokens.user("author"), "author")
    statuses = ("draft", "in_review", "approved", "published")
    theirs = {s: await tutorial(db, gone.id, s) for s in statuses}
    for user in (gone, other):
        r = await api.put(
            f"/api/v1/progress/{theirs['published']}",
            json={"read_percentage": 40},
            headers=user.headers,
        )
        assert r.status_code == 200, r.text
        await db.notifications.insert_one(
            {"user_id": user.id, "message": "Hello", "created_at": datetime.now(UTC)}
        )
    assert await left(db, gone) == {"progress": 1, "notifications": 1}

    await db.users.delete_one({"_id": ObjectId(gone.id)})
    for _ in range(2):  # Kafka may deliver it twice
        await dispatch("user.deleted", {"user_id": gone.id, "email": "x@x.test"})

    assert await left(db, gone) == {"progress": 0, "notifications": 0}
    assert await left(db, other) == {"progress": 1, "notifications": 1}
    for status, tutorial_id in theirs.items():
        doc = await db.tutorials.find_one({"_id": ObjectId(tutorial_id)})
        assert (doc["status"], doc["author_id"]) == (status, gone.id)


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("PUT", "", {"read_percentage": 40}),
        (
            "POST",
            "/quiz",
            {"quiz_block_id": "q1", "score": 1, "max_score": 2, "passed": False},
        ),
        ("POST", "/flashcards/b1/progress", {"card_id": "c1", "known": True}),
        ("POST", "/procedure/b1/progress", {"step_id": "s1", "checked": True}),
    ],
)
async def test_an_open_page_brings_no_progress_back(
    api, db, tokens, dispatch, method, path, body
):
    reader = await account(db, tokens.user("student"))
    url = f"/api/v1/progress/{await tutorial(db, str(ObjectId()), 'published')}{path}"
    r = await api.request(method, url, json=body, headers=reader.headers)
    assert r.status_code == 200, r.text

    await db.users.delete_one({"_id": ObjectId(reader.id)})
    await dispatch("user.deleted", {"user_id": reader.id, "email": "x@x.test"})
    # The access token still works for up to 15 minutes.
    r = await api.request(method, url, json=body, headers=reader.headers)
    assert r.status_code == 401
    assert await left(db, reader) == {"progress": 0, "notifications": 0}


@pytest.mark.parametrize("topic", ["tutorial.published", "tutorial.unpublished"])
async def test_a_tutorial_whose_author_is_gone_notifies_nobody(
    api, db, tokens, dispatch, topic
):
    here = await account(db, tokens.user("author"), "author")
    gone = tokens.user("author")  # no account
    for author in (here, gone):
        about = {"tutorial_id": await tutorial(db, author.id, "approved")}
        await dispatch(topic, about)
    assert (await left(db, here))["notifications"] == 1
    assert (await left(db, gone))["notifications"] == 0


async def test_a_reviewer_deleted_while_being_notified_keeps_nothing(
    api, db, tokens, dispatch, monkeypatch
):
    """The account goes after the reviewers are listed and before their
    notifications are stored."""
    import kafka.consumer as consumer

    stays = await account(db, tokens.user("editor"), "editor")
    goes = await account(db, tokens.user("editor"), "editor")
    tutorial_id = await tutorial(db, str(ObjectId()), "in_review")
    real = consumer._take_back_if_tutorial_gone

    async def delete_first(*args):
        await db.users.delete_one({"_id": ObjectId(goes.id)})
        await real(*args)

    monkeypatch.setattr(consumer, "_take_back_if_tutorial_gone", delete_first)
    await dispatch("tutorial.submitted", {"tutorial_id": tutorial_id})
    assert (await left(db, stays))["notifications"] == 1
    assert (await left(db, goes))["notifications"] == 0
