"""The API test helpers (techlearn_common.testing, Test Strategy 4.1).

The tokens they mint must pass the services' token check, and the fake Kafka
must catch every event without touching Kafka or the outbox. With TL_IMPL=service,
run from a service's folder, they check that service's `utils/auth.py` and
`kafka/producer.py`; a service without one skips that test.
"""

import asyncio
import os
from pathlib import Path

import pytest

SERVICE = os.environ.get("TL_IMPL") == "service"
if SERVICE:
    pytest.importorskip(
        "pytest_asyncio"
    )  # a service without the API test tools skips these
from techlearn_common.testing import (  # noqa: E402,F401
    TEST_SIGNING_KEY,
    KafkaRecorder,
    fake_kafka,
    kafka_events,
    mint_access_token,
    overtake,
    own_fields,
)


def service_keys():
    """The key pair the service checks with: the one test_auth.py has set if it
    ran first, or the test key."""
    from techlearn_common.auth import load_private_key, public_key_text

    key = os.environ.setdefault("TOKEN_SIGNING_KEY", TEST_SIGNING_KEY)
    os.environ.setdefault("TOKEN_PUBLIC_KEYS", public_key_text(load_private_key(key)))
    return key


def decoder():
    """The token check under test, and the key it uses."""
    if SERVICE:
        if not Path("utils/auth.py").is_file():
            pytest.skip("this service doesn't check tokens")
        key = service_keys()
        from utils import auth

        return auth.decode_access_token, key
    pytest.importorskip("jwt")
    from techlearn_common.auth import (
        AccessTokenVerifier,
        load_private_key,
        public_key_text,
    )

    public = public_key_text(load_private_key(TEST_SIGNING_KEY))
    return AccessTokenVerifier(public).decode, TEST_SIGNING_KEY


@pytest.mark.parametrize("role", ["admin", "editor", "author", "viewer", "student"])
def test_a_minted_token_passes_the_token_check(role):
    decode, key = decoder()
    claims = decode(mint_access_token(key, role, "a" * 24))
    assert (claims["sub"], claims["role"], claims["type"]) == ("a" * 24, role, "access")


def test_extra_claims_override_for_refused_tokens():
    decode, key = decoder()
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as refused:
        decode(mint_access_token(key, "admin", type="refresh"))
    assert refused.value.status_code == 401
    with pytest.raises(HTTPException):
        decode(mint_access_token(key, "admin", minutes=-1))


@pytest.fixture
def faked(monkeypatch, request):
    """(events, publish, recorder): the service's producer through the
    `kafka_events` fixture, or in the package a producer of its own."""
    if SERVICE:
        if not Path("kafka/producer.py").is_file():
            pytest.skip("this service doesn't publish events")
        service_keys()
        from kafka import producer

        return (
            producer.events,
            producer.publish,
            request.getfixturevalue("kafka_events"),
        )
    pytest.importorskip("aiokafka")
    from techlearn_common.events import EventProducer

    events = EventProducer(
        "127.0.0.1:1", get_db=lambda: pytest.fail("the outbox was used")
    )
    return events, events.publish, fake_kafka(monkeypatch, events)


def test_the_fake_kafka_records_events_and_never_connects(faked):
    events, publish, recorder = faked

    async def scenario():
        await events.start()  # would connect and drain: both are off
        await publish("thing.created", {"id": 1, "nested": {"a": 1}})
        sent = await events.drain_once()
        await events.stop()
        return sent

    assert asyncio.run(scenario()) == 0
    assert recorder.events == [("thing.created", {"id": 1, "nested": {"a": 1}})]
    assert recorder.topics == ["thing.created"]
    assert recorder.payloads("thing.created") == [{"id": 1, "nested": {"a": 1}}]


def test_with_kafka_down_the_event_goes_to_the_outbox(faked):
    events, publish, recorder = faked
    queued = []

    class Outbox:
        async def insert_one(self, doc):
            queued.append(doc)

    class DB:
        event_outbox = Outbox()

    saved = events.get_db
    events.get_db = lambda: DB()
    try:
        recorder.down = True
        asyncio.run(publish("thing.created", {"id": 2}))
    finally:
        events.get_db = saved
    assert recorder.events == []
    assert [(d["topic"], own_fields(d["payload"])) for d in queued] == [
        ("thing.created", {"id": 2})
    ]


def test_the_recorder_starts_empty():
    recorder = KafkaRecorder()
    assert recorder.events == [] and recorder.down is False


def test_overtake_runs_the_other_work_before_each_call_in_turn(monkeypatch, request):
    pytest.importorskip("pymongo")
    from pymongo.asynchronous.collection import AsyncCollection

    done = []

    def recorded(name):
        async def call(self, who):
            done.append((who, name))

        return call

    for name in ("find_one", "insert_one"):
        monkeypatch.setattr(AsyncCollection, name, recorded(name))
    collection = AsyncCollection.__new__(AsyncCollection)  # no server needed
    run = request.getfixturevalue("overtake")

    async def seed(who):
        await AsyncCollection.find_one(collection, who)
        await AsyncCollection.insert_one(collection, who)

    def order(at):
        done.clear()
        reached = asyncio.run(run(lambda: seed("a"), lambda: seed("b"), at))
        return reached, "".join(who for who, _ in done)

    assert order(0) == (True, "bbaa")
    assert order(1) == (True, "abba")
    assert order(2) == (False, "aa")  # `a` makes two calls
