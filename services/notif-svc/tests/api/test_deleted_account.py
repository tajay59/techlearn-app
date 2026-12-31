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


async def test_failed_events_with_the_persons_id_go_too(db, process):
    events = [
        ("asset.ready", {"uploaded_by": "u1"}),
        ("tutorial.submitted", {"author_id": "u1"}),
        ("session.ended", {"user_id": "u1"}),
        ("asset.ready", {"uploaded_by": "u2"}),
        # What a service still has to remove must stay known.
        ("user.deleted", {"user_id": "u1", "email": GONE}),
    ]
    await db.event_dead_letters.insert_many(
        [{"topic": topic, "payload": payload} for topic, payload in events]
    )
    await process("user.deleted", {"user_id": "u1", "email": GONE})
    left = await db.event_dead_letters.find().to_list(length=None)
    assert [(d["topic"], d["payload"]) for d in left] == events[3:]


async def test_emails_that_kafka_hasnt_taken_yet_go_too(db, process):
    events = [
        ("email.user_invited", {"email": GONE, "invite_token": "t"}),
        ("email.user_invited", {"email": OTHER, "invite_token": "t"}),
        ("tutorial.submitted", {"author_id": "u1"}),
        # The deletion itself, still waiting for the other services
        ("user.deleted", {"user_id": "u1", "email": GONE}),
    ]
    await db.event_outbox.insert_many(
        [{"topic": topic, "payload": payload} for topic, payload in events]
    )
    await process("user.deleted", {"user_id": "u1", "email": GONE})
    left = await db.event_outbox.find().to_list(length=None)
    assert [(d["topic"], d["payload"]) for d in left] == events[1:]


async def test_an_email_to_an_account_being_deleted_is_not_sent(db, process, sent):
    await db.users.insert_one({"email": GONE, "deleted_at": "2026-12-24T00:00:00Z"})
    await process("email.account_notice", {"kind": "account_exists", "email": GONE})
    assert sent == []


@pytest.fixture
def sent(monkeypatch):
    import handlers

    out = []

    async def send_email(subject, to, html, plain):
        out.append(to)

    monkeypatch.setattr(handlers, "send_email", send_email)
    return out


ACCOUNT_EMAILS = [
    (
        "email.user_invited",
        {"full_name": "A", "role": "student", "invite_token": "t", "valid_days": 7},
    ),
    ("email.account_notice", {"kind": "account_exists"}),
]


@pytest.mark.parametrize(("topic", "payload"), ACCOUNT_EMAILS)
async def test_an_email_that_waited_until_the_account_was_gone(
    db, process, sent, topic, payload
):
    await db.users.insert_one({"email": OTHER})
    await process("user.deleted", {"user_id": "u1", "email": GONE})
    for email in (GONE, OTHER):
        await process(topic, {**payload, "email": email})
    assert sent == [OTHER]
    assert await addresses(db) == ([OTHER], [])


async def test_a_sign_up_code_needs_no_account(db, process, sent):
    await process(
        "email.otp", {"email": OTHER, "otp": "123456", "type": "registration"}
    )
    assert sent == [OTHER]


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
