"""Deleting an account (DATA_SCHEMA 13.3), and how long the records about
people are kept (D-4), with a real MongoDB and a fake Kafka."""

import pytest
from bson import ObjectId

pytestmark = pytest.mark.asyncio

USERS = "/api/v1/users"


async def test_a_deletion_tells_the_other_services_whose_data_to_remove(
    api, db, kafka_events, tokens
):
    person = ObjectId()
    await db.users.insert_one(
        {"_id": person, "username": "ann", "email": "ann@example.com", "role": "author"}
    )

    refused = await api.delete(
        f"{USERS}/{person}", headers=tokens.user("editor").headers
    )
    assert refused.status_code == 403
    assert await db.users.count_documents({"_id": person}) == 1
    assert kafka_events.events == []

    admin = tokens.user("admin")
    r = await api.delete(f"{USERS}/{person}", headers=admin.headers)
    assert r.status_code == 204, r.text
    assert await db.users.count_documents({"_id": person}) == 0
    assert kafka_events.payloads("user.deleted") == [
        {"user_id": str(person), "email": "ann@example.com"}
    ]

    kafka_events.clear()
    again = await api.delete(f"{USERS}/{person}", headers=admin.headers)
    assert again.status_code == 404
    assert kafka_events.events == []


@pytest.mark.parametrize(
    ("collection", "field", "days"),
    [
        ("email_logs", "created_at", 90),
        ("notifications", "created_at", 365),
        ("handled_events", "handled_at", 14),
    ],
)
async def test_records_expire(api, db, collection, field, days):
    lifetimes = {
        tuple(index["key"]): index["expireAfterSeconds"]
        async for index in await db[collection].list_indexes()
        if "expireAfterSeconds" in index
    }
    assert lifetimes == {(field,): days * 24 * 60 * 60}


async def test_an_index_that_never_expired_is_replaced(api, db):
    """As on a database where someone added the plain index by hand."""
    from db.indexes import create_indexes

    await db.email_logs.drop_index("created_at_1")
    await db.email_logs.create_index("created_at")
    await create_indexes()
    info = await db.email_logs.index_information()
    assert info["created_at_1"]["expireAfterSeconds"] == 90 * 24 * 60 * 60


@pytest.mark.parametrize("bad", ["not-an-id", "675f9a1c2b3e4d5f6a7b8c9"])
async def test_an_id_that_isnt_well_formed_names_nobody(api, tokens, bad):
    admin = tokens.user("admin").headers
    answers = [
        await api.get(f"{USERS}/{bad}", headers=admin),
        await api.put(f"{USERS}/{bad}", json={"full_name": "Ann"}, headers=admin),
        await api.delete(f"{USERS}/{bad}", headers=admin),
    ]
    assert [r.status_code for r in answers] == [404, 404, 404]
