"""A learner's list of started tutorials (PRD LRN-3) says what each one is
called, because a learner may not read a tutorial by its ID."""

from datetime import UTC, datetime, timedelta

import pytest
from bson import ObjectId

pytestmark = pytest.mark.asyncio

AT = datetime(2026, 12, 16, 14, 2, 11, tzinfo=UTC)


def tutorial(status: str, **more) -> dict:
    slug = str(ObjectId())
    return {
        "_id": ObjectId(),
        "slug": slug,
        "title": f"Title of {slug}",
        "category": "IoT",
        "metadata": {"difficulty": "beginner", "read_time_minutes": 8},
        "status": status,
        "author_id": ObjectId(),
        **more,
    }


async def listed(api, db, reader, started: list) -> list[dict]:
    """The reader's list, after starting these tutorials, the last one first."""
    for n, tutorial_id in enumerate(started):
        await db.progress.insert_one(
            {
                "user_id": ObjectId(reader.id),
                "tutorial_id": tutorial_id,
                "read_percentage": 40,
                "last_accessed": AT - timedelta(hours=n),
            }
        )
    r = await api.get("/api/v1/progress", headers=reader.headers)
    assert r.status_code == 200, r.text
    return r.json()["data"]


async def test_a_started_tutorial_has_its_title_and_address(api, db, tokens):
    known = tutorial("published")
    plain = tutorial("published", metadata={})  # published before it had a difficulty
    await db.tutorials.insert_many([known, plain])
    rows = await listed(api, db, tokens.user("student"), [known["_id"], plain["_id"]])
    assert [row["tutorial"] for row in rows] == [
        {
            "slug": known["slug"],
            "title": known["title"],
            "category": "IoT",
            "difficulty": "beginner",
        },
        {
            "slug": plain["slug"],
            "title": plain["title"],
            "category": "IoT",
            "difficulty": None,
        },
    ]
    assert rows[0]["tutorial_id"] == str(known["_id"])


@pytest.mark.parametrize("status", ["draft", "in_review", "approved", "archived"])
async def test_one_that_is_not_published_has_no_title(api, db, tokens, status):
    hidden = tutorial(status)
    await db.tutorials.insert_one(hidden)
    rows = await listed(api, db, tokens.user("student"), [hidden["_id"], ObjectId()])
    assert [row["tutorial"] for row in rows] == [None, None]
    assert rows[0]["read_percentage"] == 40


async def test_a_learner_who_has_not_started_anything(api, db, tokens):
    assert await listed(api, db, tokens.user("student"), []) == []
