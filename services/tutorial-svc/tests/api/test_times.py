"""Every time in an answer is in UTC and says so (docs/api/README.md, section
4.4): a browser reads a time without an offset as local time."""

from datetime import UTC, datetime, timedelta

import pytest

pytestmark = pytest.mark.asyncio

AT = datetime(2026, 12, 16, 14, 2, 11, 482000, tzinfo=UTC)


async def test_a_list_has_the_same_times_fresh_and_from_the_cache(api, db):
    await db.tutorials.insert_one(
        {"title": "Radio", "slug": "radio", "status": "published", "published_at": AT}
    )
    for _ in ("fresh", "cached"):
        r = await api.get("/api/v1/tutorials/published")
        (tutorial,) = r.json()["data"]
        time = datetime.fromisoformat(tutorial["published_at"])
        assert "T" in tutorial["published_at"]
        assert (time, time.utcoffset()) == (AT, timedelta(0))


async def test_a_time_read_back_says_its_offset(api, tokens):
    author = tokens.user("author")
    before = datetime.now(UTC) - timedelta(seconds=1)
    r = await api.post(
        "/api/v1/tutorials", json={"title": "Radio"}, headers=author.headers
    )
    created = datetime.fromisoformat(r.json()["created_at"])
    assert before <= created <= datetime.now(UTC)  # only comparable with an offset
    listed = await api.get("/api/v1/tutorials", headers=author.headers)
    assert datetime.fromisoformat(
        listed.json()["data"][0]["created_at"]
    ).utcoffset() == (timedelta(0))
