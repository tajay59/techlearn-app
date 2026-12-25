"""One reader role, `viewer` (PRD ACC-9), with a real MongoDB; and the owner's
migration 0010. Older accounts are `student` until it has run."""

import importlib.util
from datetime import UTC, datetime
from pathlib import Path

import pytest
from bson import ObjectId

pytestmark = pytest.mark.asyncio

USERS = "/api/v1/users"
SCRIPT = Path(__file__).parents[4] / "scripts/migrations/0010-reader-role.py"


async def account(db, role: str) -> str:
    made = await db.users.insert_one(
        {
            "username": f"u{ObjectId()}",
            "email": f"{ObjectId()}@example.org",
            "full_name": "Ann Example",
            "role": role,
            "is_active": True,
            "created_at": datetime.now(UTC),
        }
    )
    return str(made.inserted_id)


async def test_an_older_reader_is_a_viewer(api, db, tokens, kafka_events):
    admin = tokens.user("admin").headers
    ann = await account(db, "student")
    r = await api.get(f"{USERS}/{ann}", headers=admin)
    assert r.json()["role"] == "viewer"

    # Saving the account as the page shows it changes no role: nobody is signed
    # out, and the audit log says nothing of it.
    body = {"full_name": "Ann B.", "role": "viewer"}
    r = await api.put(f"{USERS}/{ann}", json=body, headers=admin)
    assert r.status_code == 200 and r.json()["role"] == "viewer"
    assert await db.audit_log.count_documents({}) == 0
    assert kafka_events.payloads("session.ended") == []

    ben = await account(db, "student")
    r = await api.put(f"{USERS}/{ben}", json={"role": "author"}, headers=admin)
    assert r.json()["role"] == "author"
    [entry] = await db.audit_log.find().to_list()
    assert entry["details"] == {"role_from": "viewer", "role_to": "author"}


@pytest.mark.parametrize("role", [{}, {"role": "viewer"}, {"role": "student"}])
async def test_an_invited_reader_is_a_viewer(api, db, tokens, kafka_events, role):
    """`student` may still come from a page opened before the update."""
    body = {"email": "ann@example.org", "full_name": "Ann Example", **role}
    admin = tokens.user("admin").headers
    r = await api.post(f"{USERS}/invite", json=body, headers=admin)
    assert r.status_code == 201, r.text
    assert (await db.users.find_one())["role"] == "viewer"
    assert kafka_events.payloads("email.user_invited")[0]["role"] == "viewer"


async def test_the_migration_leaves_one_reader_role(api, db):
    spec = importlib.util.spec_from_file_location("migration", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for role in ("student", "student", "viewer", "author"):
        await account(db, role)
    before = await db.users.find().sort("_id", 1).to_list()

    assert await module.migrate(db, apply=False) == 2
    assert await db.users.find().sort("_id", 1).to_list() == before
    assert await db.schema_migrations.count_documents({}) == 0

    assert await module.migrate(db, apply=True) == 2
    assert await module.migrate(db, apply=True) == 0
    roles = [user["role"] async for user in db.users.find().sort("_id", 1)]
    assert roles == ["viewer", "viewer", "viewer", "author"]
    assert await db.schema_migrations.count_documents({"_id": module.NAME}) == 1
