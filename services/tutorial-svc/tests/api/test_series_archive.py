"""An archived series comes back as a draft (TC-SER-19), with a real MongoDB. Its tutorials
were free meanwhile, and one tutorial is in one series at most (PRD SER-7)."""

import pytest
import pytest_asyncio
from bson import ObjectId

pytestmark = pytest.mark.asyncio

SERIES = "/api/v1/series"


@pytest_asyncio.fixture
async def archived(api, db, tokens):
    """(series ID, its tutorials' IDs, the admin who wrote and archived it)"""
    admin = tokens.user("admin")
    parts = [
        (
            await db.tutorials.insert_one(
                {
                    "title": title,
                    "slug": title.lower(),
                    "author_id": admin.id,
                    "status": "published",
                    "series_id": None,
                }
            )
        ).inserted_id
        for title in ("One", "Two")
    ]
    series_id = await made(api, admin, "Basics", parts)
    assert (await act(api, series_id, "archive", admin)).status_code == 200
    assert await members(db, series_id) == []
    return series_id, parts, admin


async def made(api, user, title: str, parts) -> str:
    content = {
        "title": title,
        "summary": "Where to begin",
        "items": [{"tutorial_id": str(p)} for p in parts],
    }
    r = await api.post(SERIES, json={"content": content}, headers=user.headers)
    assert r.status_code == 201, r.text
    return r.json()["id"]


async def act(api, series_id: str, action: str, user):
    return await api.post(f"{SERIES}/{series_id}/{action}", headers=user.headers)


async def members(db, series_id: str) -> list[str]:
    found = db.tutorials.find({"series_id": ObjectId(series_id)}).sort("title")
    return [t["title"] async for t in found]


async def test_it_comes_back_with_its_tutorials(api, db, tokens, archived):
    series_id, _, admin = archived
    for role in ("author", "editor"):
        r = await act(api, series_id, "unarchive", tokens.user(role))
        assert r.status_code == 403
    r = await act(api, series_id, "unarchive", admin)
    assert (r.status_code, r.json()["status"]) == (200, "draft")
    assert await members(db, series_id) == ["One", "Two"]
    assert (await act(api, series_id, "unarchive", admin)).status_code == 409
    for action in ("submit", "approve", "publish"):
        r = await act(api, series_id, action, admin)
        assert r.status_code == 200, r.text


async def test_a_tutorial_that_joined_another_series_stays_there(api, db, archived):
    series_id, parts, admin = archived
    other = await made(api, admin, "Other", parts[1:])
    assert (await act(api, series_id, "unarchive", admin)).status_code == 200
    assert await members(db, series_id) == ["One"]
    assert await members(db, other) == ["Two"]

    r = await act(api, series_id, "submit", admin)
    assert (r.status_code, "“Two”" in r.json()["detail"]) == (409, True)
    assert (await db.series.find_one({"_id": ObjectId(series_id)}))["status"] == "draft"

    # Free again: it needs no save, submitting takes it back.
    assert (await act(api, other, "archive", admin)).status_code == 200
    assert (await act(api, series_id, "submit", admin)).status_code == 200
    assert await members(db, series_id) == ["One", "Two"]
