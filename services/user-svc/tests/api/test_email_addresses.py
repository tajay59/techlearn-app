"""E-mail addresses in small letters (Data Schema C-3) and the indexes of
`users` (C-4), with a real MongoDB; and the owner's migrations 0007 and 0008."""

import importlib.util
from datetime import UTC, datetime
from pathlib import Path

import pytest
from pymongo.errors import DuplicateKeyError

from techlearn_common.emails import find_by_email

pytestmark = pytest.mark.asyncio

USERS = "/api/v1/users"
MIGRATIONS = Path(__file__).parents[4] / "scripts" / "migrations"


def migration(name: str):
    spec = importlib.util.spec_from_file_location("migration", MIGRATIONS / name)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def everything(db) -> dict:
    return {
        name: await db[name].find().sort("_id", 1).to_list()
        for name in ("users", "email_logs", "schema_migrations")
    }


async def invite(api, admin, email: str, status: int = 201) -> dict:
    body = {"email": email, "full_name": "Ann Example", "role": "author"}
    r = await api.post(f"{USERS}/invite", json=body, headers=admin.headers)
    assert r.status_code == status, r.text
    return r.json()


async def test_an_invitation_ignores_capitals(api, db, tokens, kafka_events):
    admin = tokens.user("admin")
    first = await invite(api, admin, "Ann@Example.org")
    assert first["email"] == "ann@example.org"
    # The same person: a new link, not a second account.
    again = await invite(api, admin, "ANN@example.org")
    assert again["id"] == first["id"]
    await db.users.update_one(
        {}, {"$set": {"invite_status": "active", "email": "Ann@Example.org"}}
    )
    await invite(api, admin, "ann@example.org", status=409)
    sent = kafka_events.payloads("email.user_invited")
    assert {e["email"] for e in sent} == {"ann@example.org"}


async def test_only_an_address_or_a_name_that_is_there_must_be_unique(api, db):
    await db.users.insert_many([{"full_name": "Deleted"}, {"full_name": "Deleted"}])
    await db.users.insert_one({"email": "ann@example.org", "username": "ann"})
    for taken in ({"email": "ann@example.org"}, {"username": "ann"}):
        with pytest.raises(DuplicateKeyError):
            await db.users.insert_one(taken)


async def test_looking_someone_up_reads_an_index(api, db):
    from techlearn_common.emails import ANY_CASE

    await db.users.insert_many([{"email": f"u{i}@example.org"} for i in range(50)])
    for cursor, index in [
        (db.users.find({"email": "u3@example.org"}), "email_unique"),
        (db.users.find({"username": "u3"}), "username_unique"),
        (db.users.find({"email": "U3@example.org"}, collation=ANY_CASE), "email_any"),
    ]:
        plan = str((await cursor.explain())["queryPlanner"]["winningPlan"])
        assert index in plan and "COLLSCAN" not in plan


async def test_letters_that_only_the_database_takes_for_equal(api, db):
    """The collation folds more than capitals; an address with such a letter is
    another person's."""
    await db.users.insert_one({"email": "\uff41nn@example.org"})  # a full-width a
    assert await find_by_email(db.users, "ann@example.org") is None


async def test_the_migration_changes_older_addresses(api, db, capsys):
    await db.users.insert_many(
        [
            {"username": "ann", "email": "Ann@Example.org"},
            {"username": "ben", "email": "ben@example.org"},
            {"username": "gone"},
        ]
    )
    await db.email_logs.insert_many([{"to": "Ann@Example.org"}, {"to": None}])
    module = migration("0007-email-addresses.py")

    before = await everything(db)
    result = await module.migrate(db, apply=False)
    module.report(result, apply=False)
    assert "users: would change 1" in capsys.readouterr().out
    assert await everything(db) == before

    assert await module.migrate(db, apply=True) == result
    assert await db.users.distinct("email") == ["ann@example.org", "ben@example.org"]
    assert await db.email_logs.distinct("to") == [None, "ann@example.org"]
    assert await db.schema_migrations.find_one({"_id": module.NAME})
    assert (await module.migrate(db, apply=True))["changed"] == {
        "users": 0,
        "email_logs": 0,
    }


async def test_the_migration_stops_at_two_accounts_with_one_address(api, db, capsys):
    await db.users.insert_many(
        [
            {
                "username": "ann",
                "email": "Ann@example.org",
                "role": "author",
                "last_login": datetime(2026, 12, 20, tzinfo=UTC),
            },
            {"username": "ann2", "email": "ann@example.org", "role": "viewer"},
            {"username": "ben", "email": "Ben@example.org", "role": "viewer"},
        ]
    )
    before = await everything(db)
    module = migration("0007-email-addresses.py")
    module.report(await module.migrate(db, apply=True), apply=True)
    out = capsys.readouterr().out
    assert "Ann@example.org  ann, author, signed in 2026-12-20" in out
    assert "ann@example.org  ann2, viewer, never signed in" in out
    assert "Ben" not in out and "Nothing changed" in out
    assert await everything(db) == before


async def test_surplus_indexes_go_once_their_replacement_is_there(api, db, capsys):
    module = migration("0008-surplus-indexes.py")
    await db.users.create_index("email", unique=True)  # as the previous release does
    await db.users.create_index("username", unique=True)
    await db.tutorials.create_index("status")  # tutorial-svc hasn't started yet

    dry = await module.migrate(db, apply=False)
    assert ("users", "email_1", "removed") in dry
    assert "email_1" in await db.users.index_information()

    assert module.report(await module.migrate(db, apply=True), apply=True) == 1
    assert "tutorials.status_1: KEPT" in capsys.readouterr().out
    assert not await db.schema_migrations.find_one({"_id": module.NAME})
    left = set(await db.users.index_information())
    assert {"email_unique", "username_unique", "email_any_case"} <= left
    assert not {"email_1", "username_1"} & left

    await db.tutorials.create_index([("status", 1), ("published_at", -1)])
    result = await module.migrate(db, apply=True)
    assert ("tutorials", "status_1", "removed") in result
    assert ("users", "email_1", "gone") in result
    assert module.report(result, apply=True) == 0
    assert await db.schema_migrations.find_one({"_id": module.NAME})
