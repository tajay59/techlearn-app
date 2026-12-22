"""A deleted account's address goes from the e-mail records (DATA_SCHEMA
13.3), with a real MongoDB."""

import pytest

pytestmark = pytest.mark.asyncio

GONE, OTHER = "ann@example.com", "joann@example.com"


@pytest.fixture
def process(db, monkeypatch):
    import kafka.consumer as consumer

    monkeypatch.setattr(consumer, "get_db", lambda: db)
    return consumer._process


async def addresses(db) -> tuple[list, list]:
    logs = await db.email_logs.find().sort("to", 1).to_list(length=None)
    failed = await db.event_dead_letters.find().to_list(length=None)
    return [d["to"] for d in logs], [d["payload"].get("email") for d in failed]


async def test_only_the_deleted_address_is_forgotten(db, process):
    for email in (GONE, GONE, OTHER):
        await db.email_logs.insert_one({"to": email, "status": "sent"})
        await db.event_dead_letters.insert_one(
            {"topic": "email.otp", "payload": {"email": email}}
        )
    for _ in range(2):  # Kafka may deliver it twice
        await process("user.deleted", {"user_id": "u1", "email": GONE})
    assert await addresses(db) == ([OTHER], [OTHER])


@pytest.mark.parametrize(
    "payload", [{"user_id": "u1"}, {"user_id": "u1", "email": None}]
)
async def test_an_event_without_an_address_removes_nothing(db, process, payload):
    """Events from before the address was added wait in Kafka for up to 7 days;
    and a failed event without an address must not match them."""
    await db.email_logs.insert_one({"to": OTHER, "status": "sent"})
    await db.event_dead_letters.insert_one({"topic": "session.ended", "payload": {}})
    await process("user.deleted", payload)
    assert await addresses(db) == ([OTHER], [None])


async def test_the_service_listens_for_deletions():
    import kafka.consumer as consumer

    assert "user.deleted" in consumer.TOPICS
