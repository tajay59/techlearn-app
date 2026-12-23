"""The list behind the Dashboard and Admin › Tutorials (PRD PUB-6)."""

import pytest

pytestmark = pytest.mark.asyncio

TUTORIALS = "/api/v1/tutorials"


async def create(api, user, title: str) -> None:
    r = await api.post(TUTORIALS, json={"title": title}, headers=user.headers)
    assert r.status_code == 201, r.text


async def titles(api, user, query: str = "") -> list[str]:
    r = await api.get(f"{TUTORIALS}{query}", headers=user.headers)
    assert r.status_code == 200, r.text
    return [t["title"] for t in r.json()["data"]]


async def test_authors_get_their_own_tutorials_and_editors_everyones(api, db, tokens):
    ann, ben = tokens.user("author"), tokens.user("author")
    await create(api, ann, "Ann's")
    await create(api, ben, "Ben's")
    assert await titles(api, ann) == ["Ann's"]
    assert await titles(api, ben, "?status=draft") == ["Ben's"]
    assert await titles(api, ben, "?status=published") == []
    for role in ("editor", "admin"):
        assert await titles(api, tokens.user(role)) == ["Ben's", "Ann's"]


async def test_learners_get_no_list(api, tokens):
    r = await api.get(TUTORIALS, headers=tokens.user("student").headers)
    assert r.status_code == 403
