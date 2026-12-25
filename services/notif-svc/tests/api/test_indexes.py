"""Records of sent e-mails expire (Data Schema D-4), and are found by address
whatever its capitals (C-3), with a real MongoDB."""

import pytest

pytestmark = pytest.mark.asyncio


async def test_records_go_after_90_days_and_are_found_by_address(db):
    info = await db.email_logs.index_information()
    assert info["created_at_1"]["expireAfterSeconds"] == 90 * 24 * 60 * 60
    assert info["to_any_case"]["collation"]["strength"] == 2


async def test_a_deleted_persons_older_records_go_too(db, monkeypatch):
    import kafka.consumer as consumer

    monkeypatch.setattr(consumer, "get_db", lambda: db)
    for name, field in (
        ("email_logs", "to"),
        ("event_outbox", "topic"),
        ("event_dead_letters", "topic"),
    ):
        await db[name].insert_many(
            [
                {field: address, "payload": {"email": address}}
                for address in ("Ann@Example.org", "ann@example.org", "ben@example.org")
            ]
        )
    await consumer._process(
        "user.deleted", {"user_id": "1", "email": "ann@example.org"}
    )
    for name in ("email_logs", "event_outbox", "event_dead_letters"):
        left = await db[name].find().to_list()
        assert [d["payload"]["email"] for d in left] == ["ben@example.org"], name


async def test_an_account_spelled_another_way_is_not_gone(db, monkeypatch):
    import kafka.consumer as consumer

    monkeypatch.setattr(consumer, "get_db", lambda: db)
    await db.users.insert_one({"email": "Ann@example.org"})
    for address, gone in (("ann@example.org", False), ("ben@example.org", True)):
        event = {"email": address}
        assert await consumer._account_gone("email.user_invited", event) is gone
