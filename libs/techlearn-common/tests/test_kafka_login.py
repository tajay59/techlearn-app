"""Each service signs in to Kafka as its own user (ADR-0033)."""

from typing import Any

import pytest

pytest.importorskip("aiokafka")

from techlearn_common import consumer, events  # noqa: E402
from techlearn_common.kafka import connection  # noqa: E402

SIGNED_IN = {
    "bootstrap_servers": "kafka:9092",
    "security_protocol": "SASL_PLAINTEXT",
    "sasl_mechanism": "SCRAM-SHA-512",
    "sasl_plain_username": "auth_svc",
    "sasl_plain_password": "for tests",
}
UNUSED: Any = None  # no database and no handler: nothing gets that far
LOGIN = {"username": "auth_svc", "password": "for tests"}


class Made(Exception):
    """Instead of a client: tells with which options it was asked for."""

    def __init__(self, *_args, **options):
        self.options = options


def raises(*args, **options):
    raise Made(*args, **options)


def test_without_a_user_name_there_is_no_sign_in():
    assert connection("kafka:9092") == {"bootstrap_servers": "kafka:9092"}


def test_a_user_name_and_password_sign_in():
    assert connection("kafka:9092", **LOGIN) == SIGNED_IN


@pytest.mark.asyncio
async def test_the_producer_and_its_admin_client_sign_in(monkeypatch):
    monkeypatch.setattr(events, "AIOKafkaProducer", raises)
    monkeypatch.setattr(events, "AIOKafkaAdminClient", raises)
    ev = events.EventProducer("kafka:9092", UNUSED, {"a.topic": {}}, **LOGIN)
    with pytest.raises(Made) as made:
        await ev._connect()
    assert SIGNED_IN.items() <= made.value.options.items()
    with pytest.raises(Made) as made:
        await ev._ensure_topics()
    assert made.value.options == SIGNED_IN


@pytest.mark.asyncio
async def test_the_consumer_signs_in(monkeypatch):
    monkeypatch.setattr(consumer, "AIOKafkaConsumer", raises)
    ev = consumer.EventConsumer(
        "kafka:9092", UNUSED, "auth-svc", ["a.topic"], UNUSED, **LOGIN
    )
    with pytest.raises(Made) as made:
        await ev._run()
    assert SIGNED_IN.items() <= made.value.options.items()
