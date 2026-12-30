"""Nobody approves a series they wrote or submitted, except the only active
admin (TC-SER-20), with a real MongoDB."""

import pytest
from bson import ObjectId

pytestmark = pytest.mark.asyncio

SERIES = "/api/v1/series"
REFUSED = "Someone else has to approve a series you wrote or submitted"


async def staff(db, tokens, role: str):
    user = tokens.user(role)
    await db.users.insert_one(
        {
            "_id": ObjectId(user.id),
            "username": user.id,
            "role": role,
            "is_active": True,
        }
    )
    return user


async def submitted(api, db, author) -> str:
    """The address of a series of `author` that is under review."""
    part = await db.tutorials.insert_one(
        {
            "title": "One",
            "slug": "one",
            "author_id": author.id,
            "status": "published",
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
    url = f"{SERIES}/{r.json()['id']}"
    r = await api.post(f"{url}/submit", headers=author.headers)
    assert r.status_code == 200, r.text
    return url


@pytest.mark.parametrize("role", ["editor", "admin"])
async def test_someone_else_approves(api, db, tokens, role):
    author = await staff(db, tokens, role)
    other, _ = await staff(db, tokens, "editor"), await staff(db, tokens, "admin")
    url = await submitted(api, db, author)
    r = await api.post(f"{url}/approve", headers=author.headers)
    assert (r.status_code, r.json()["detail"]) == (403, REFUSED)
    assert (await db.series.find_one())["status"] == "in_review"
    r = await api.post(f"{url}/approve", headers=other.headers)
    assert r.status_code == 200, r.text
    assert (await db.series.find_one())["workflow"]["approved_own"] is False


async def test_the_only_active_admin_may_and_it_is_recorded(api, db, tokens):
    admin, second = [await staff(db, tokens, "admin") for _ in range(2)]
    await staff(db, tokens, "editor")
    url = await submitted(api, db, admin)
    r = await api.post(f"{url}/approve", headers=admin.headers)
    assert r.status_code == 403
    await db.users.update_one(
        {"_id": ObjectId(second.id)}, {"$set": {"is_active": False}}
    )
    r = await api.post(f"{url}/approve", headers=admin.headers)
    assert r.status_code == 200, r.text
    assert (await db.series.find_one())["workflow"]["approved_own"] is True
