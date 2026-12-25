"""A deleted author's series can still go through review (DATA_SCHEMA 13.3,
PRD SER-8), with a real MongoDB."""

from datetime import UTC, datetime

import pytest
from bson import ObjectId

pytestmark = pytest.mark.asyncio

SERIES = "/api/v1/series"


async def test_an_admin_submits_once_the_series_author_is_gone(api, db, tokens):
    """TC-SER-18: refused while the account exists, active or not."""
    author, editor, admin = (tokens.user(r) for r in ("author", "editor", "admin"))
    account = {"_id": ObjectId(author.id), "username": "ann", "role": "author"}
    await db.users.insert_one({**account, "is_active": False})
    part = await db.tutorials.insert_one(
        {
            "title": "Ohm's law",
            "slug": "ohms-law",
            "author_id": author.id,
            "status": "draft",
            "series_id": None,
        }
    )

    content = {
        "title": "Basics",
        "summary": "Where to begin",
        "items": [{"tutorial_id": str(part.inserted_id)}],
    }
    r = await api.post(SERIES, json={"content": content}, headers=author.headers)
    assert r.status_code == 201, r.text
    assert r.json()["author_gone"] is False
    url = f"{SERIES}/{r.json()['id']}"

    async def submit(user):
        return (await api.post(f"{url}/submit", headers=user.headers)).status_code

    assert await submit(admin) == 403
    await db.users.update_one(
        {"_id": account["_id"]}, {"$set": {"deleted_at": datetime.now(UTC)}}
    )
    r = await api.get(url, headers=admin.headers)
    assert r.json()["author_gone"] is True
    assert await submit(editor) == 403
    assert await submit(admin) == 200
    for action in ("approve", "publish"):
        r = await api.post(f"{url}/{action}", headers=admin.headers)
        assert r.status_code == 200, r.text
    stored = await db.series.find_one()
    assert stored["status"] == "published"
    assert stored["workflow"]["submitted_by"] == ObjectId(admin.id)
    assert str(stored["author_id"]) == author.id
