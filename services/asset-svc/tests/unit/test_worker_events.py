"""The Celery worker sends its events itself, without the shared producer: they
must have what every event has (docs/api/README.md, decision A-3)."""

import json

import aiokafka
import pytest

from techlearn_common.testing import own_fields
from workers import transcode_task

EVENT = {"asset_id": "a1", "uploaded_by": "u1"}


class Kafka:
    def __init__(self, sent, up=True):
        self.sent, self.up = sent, up

    def __call__(self, **_options):
        return self

    async def start(self):
        if not self.up:
            raise OSError("no broker")

    async def send_and_wait(self, topic, value, *, key):
        self.sent.append((topic, json.loads(value), key))

    async def stop(self):
        pass


@pytest.fixture
def sent():
    return []


def test_an_event_has_an_id_a_time_a_version_and_a_key(monkeypatch, sent):
    monkeypatch.setattr(aiokafka, "AIOKafkaProducer", Kafka(sent))
    transcode_task._publish("asset.ready", EVENT)
    ((topic, event, key),) = sent
    assert (topic, own_fields(event), key) == ("asset.ready", EVENT, b"a1")


def test_with_kafka_down_the_event_waits_with_its_fields(monkeypatch, sent):
    queued = []

    class Outbox:
        insert_one = staticmethod(queued.append)

    class DB:
        event_outbox = Outbox

    monkeypatch.setattr(aiokafka, "AIOKafkaProducer", Kafka(sent, up=False))
    monkeypatch.setattr(transcode_task, "_get_db", lambda: DB)
    transcode_task._publish("asset.failed", EVENT)
    (entry,) = queued
    assert sent == []
    assert (entry["topic"], own_fields(entry["payload"])) == ("asset.failed", EVENT)
