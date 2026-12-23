"""Every list pages the same way (docs/api/README.md, section 4.5): all records
once, newest first, even when many were stored in the same instant."""

from datetime import UTC, datetime

import pytest
from bson import ObjectId

pytestmark = pytest.mark.asyncio

AT = datetime(2026, 12, 16, 14, 2, 11, tzinfo=UTC)


def tutorial(author) -> dict:
    slug = str(ObjectId())
    return {
        "slug": slug,
        "title": slug,
        "subtitle": "",
        "description": "",
        "category": "",
        "tags": [],
        "status": "draft",
        "author_id": author,
        "created_at": AT,
        "updated_at": AT,
    }


def notification(user: str) -> dict:
    return {"user_id": user, "message": "m", "event": "approved", "created_at": AT}


async def collected(api, url: str, headers) -> tuple[list[str], list[int]]:
    ids, sizes, page, pages = [], [], 1, 1
    while page <= pages:
        sign = "&" if "?" in url else "?"
        r = await api.get(f"{url}{sign}page={page}&per_page=2", headers=headers)
        assert r.status_code == 200, r.text
        body = r.json()
        pages = body["meta"]["pages"]
        assert body["meta"] == {"total": 5, "page": page, "per_page": 2, "pages": 3}
        ids += [d["id"] for d in body["data"]]
        sizes.append(len(body["data"]))
        page += 1
    return ids, sizes


async def test_every_list_pages_the_same_way(api, db, tokens):
    author, admin = tokens.user("author"), tokens.user("admin")
    owner = ObjectId(author.id)
    parent = tutorial(owner)
    collections = {
        "/api/v1/tutorials": ("tutorials", lambda n: tutorial(owner)),
        "/api/v1/tutorials/{id}/versions": (
            "versions",
            lambda n: {"tutorial_id": parent["_id"], "version_number": n},
        ),
        "/api/v1/progress": (
            "progress",
            lambda n: {
                "user_id": owner,
                "tutorial_id": ObjectId(),
                "last_accessed": AT,
            },
        ),
        "/api/v1/notifications": ("notifications", lambda n: notification(author.id)),
    }
    for url, (name, make) in collections.items():
        if "{id}" in url:
            await db.tutorials.insert_one(parent)
            url = url.replace("{id}", str(parent["_id"]))
        docs = [make(n) for n in range(5)]
        await db[name].insert_many(docs)
        ids, sizes = await collected(api, url, author.headers)
        assert ids == [str(d["_id"]) for d in reversed(docs)], url
        assert sizes == [2, 2, 1], url
    ids, _ = await collected(api, "/api/v1/notifications/admin/audit", admin.headers)
    assert len(set(ids)) == 5


async def test_the_series_lists_page_too(api, db, tokens):
    author = tokens.user("author")
    series = [
        {
            "slug": f"s{n}",
            "author_id": ObjectId(author.id),
            "status": "published",
            "listing": {"title": f"S{n}"},
            "published_at": AT,
            "updated_at": AT,
        }
        for n in range(5)
    ]
    await db.series.insert_many(series)
    newest_first = [str(s["_id"]) for s in reversed(series)]
    for url in ("/api/v1/series", "/api/v1/series/published"):
        assert (await collected(api, url, author.headers))[0] == newest_first, url
    versions = [
        {
            "series_id": series[0]["_id"],
            "version_number": n,
            "created_at": AT,
            "content": {},
        }
        for n in range(1, 6)
    ]
    await db.series_versions.insert_many(versions)
    ids, _ = await collected(
        api, f"/api/v1/series/{series[0]['_id']}/versions", author.headers
    )
    assert ids == [str(v["_id"]) for v in reversed(versions)]
