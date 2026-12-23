"""Admin > Users: every account, a page at a time (decision A-6)."""

from datetime import UTC, datetime

import pytest

pytestmark = pytest.mark.asyncio

USERS = "/api/v1/users"


async def test_an_admin_pages_through_every_account(api, db, tokens):
    people = [
        {
            "username": f"u{n}",
            "email": f"u{n}@example.com",
            "full_name": f"Person {n}",
            "role": "student",
            "is_active": True,
            "hashed_password": "secret",
            "created_at": datetime(2026, 12, 1, tzinfo=UTC),
        }
        for n in range(5)
    ]
    await db.users.insert_many(people)
    admin, names = tokens.user("admin"), []
    for page in (1, 2, 3):
        r = await api.get(
            USERS, params={"page": page, "per_page": 2}, headers=admin.headers
        )
        assert r.status_code == 200, r.text
        assert "secret" not in r.text
        assert r.json()["meta"] == {
            "total": 5,
            "page": page,
            "per_page": 2,
            "pages": 3,
        }
        names += [u["username"] for u in r.json()["data"]]
    assert names == ["u4", "u3", "u2", "u1", "u0"]


async def test_only_admins_see_the_accounts(api, tokens):
    r = await api.get(USERS, headers=tokens.user("editor").headers)
    assert r.status_code == 403
