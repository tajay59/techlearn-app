"""The Kafka producer and its outbox (techlearn_common.events, TAD RISK-14).

These pin what the copied `kafka/producer.py` files did before the shared
package replaced them, and passed against both. With TL_IMPL=service, run from
a service's folder, they test that service's `kafka/producer.py`, with its own
topics; a service without one skips them. No Kafka or MongoDB is needed: the
outbox is an in-memory stand-in, and Kafka a stand-in producer.
"""

import asyncio
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

SERVICE = os.environ.get("TL_IMPL") == "service"
if SERVICE:
    pytest.importorskip("aiokafka")  # a service without the kafka extra skips these

from techlearn_common.events import EventProducer  # noqa: E402

DAY_MS = str(24 * 60 * 60 * 1000)
TOPICS = {"thing.created": {}, "email.code": {"retention.ms": DAY_MS}}


def run(coro):
    return asyncio.run(coro)


def lookup(doc, filt):
    for key, cond in filt.items():
        if isinstance(cond, dict):
            if "$lte" in cond and not doc[key] <= cond["$lte"]:
                return False
        elif doc.get(key) != cond:
            return False
    return True


class Outbox:
    """The few collection methods the producer uses, in memory."""

    def __init__(self):
        self.docs = []
        self.fail_insert = False
        self._next_id = 0

    async def insert_one(self, doc):
        if self.fail_insert:
            raise RuntimeError("database down")
        self._next_id += 1
        self.docs.append({"_id": self._next_id, **doc})

    async def find_one_and_update(self, filt, update, sort):
        ((field, direction),) = sort
        matches = sorted(
            (d for d in self.docs if lookup(d, filt)),
            key=lambda d: d[field],
            reverse=direction < 0,
        )
        if not matches:
            return None
        doc = matches[0]
        before = dict(doc)
        doc.update(update.get("$set", {}))
        for k, n in update.get("$inc", {}).items():
            doc[k] = doc.get(k, 0) + n
        return before

    async def delete_one(self, filt):
        self.docs = [d for d in self.docs if not lookup(d, filt)]


class DB:
    def __init__(self):
        self.event_outbox = Outbox()


class Kafka:
    """Stands in for AIOKafkaProducer: records sends, or fails them."""

    def __init__(self):
        self.sent = []
        self.fail = False
        self.hang = False
        self.stopped = False

    async def send_and_wait(self, topic, payload):
        if self.hang:
            await asyncio.sleep(60)
        if self.fail:
            raise RuntimeError("broker down")
        self.sent.append((topic, payload))

    async def stop(self):
        self.stopped = True


class Harness:
    """One producer under test, with its outbox and Kafka stand-ins."""

    def __init__(self, ev: EventProducer):
        self.ev = ev
        self.db = DB()
        self.kafka = Kafka()
        ev.get_db = lambda: self.db
        ev.SEND_TIMEOUT = 0.05

    @property
    def topics(self):
        return self.ev.ensure_topics

    def connected(self):
        self.ev._producer, self.ev._ready = self.kafka, True
        return self

    def publish(self, topic, payload):
        return run(self.ev.publish(topic, payload))

    def drain_once(self):
        return run(self.ev.drain_once())


@pytest.fixture
def h():
    if SERVICE:
        if not Path("kafka/producer.py").is_file():
            pytest.skip("this service doesn't publish events")
        os.environ.setdefault(
            "TOKEN_SIGNING_KEY", "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
        )  # the all-zero test key
        os.environ.setdefault(
            "TOKEN_PUBLIC_KEYS", "O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik"
        )
        os.environ.setdefault(
            "MFA_ENCRYPTION_KEY", "MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA="
        )
        from kafka import producer  # the service's own module, from its folder

        ev = producer.events
        assert isinstance(ev, EventProducer)
        assert ev.ensure_topics is producer.ENSURE_TOPICS
        saved = (ev.get_db, ev._producer, ev._ready)
        yield Harness(ev)
        ev.get_db, ev._producer, ev._ready = saved
        del ev.SEND_TIMEOUT
        return
    yield Harness(EventProducer("127.0.0.1:1", get_db=None, ensure_topics=dict(TOPICS)))


def plain_topic(h):
    return next(
        (t for t, cfg in h.topics.items() if "retention.ms" not in cfg), "thing.created"
    )


def retained_topic(h):
    t = next((t for t, cfg in h.topics.items() if "retention.ms" in cfg), None)
    if t is None:
        pytest.skip("no topic with a retention here")
    return t


# publish


def test_a_connected_producer_sends_and_queues_nothing(h):
    h.connected().publish("thing.created", {"id": "1"})
    assert h.kafka.sent == [("thing.created", {"id": "1"})]
    assert h.db.event_outbox.docs == []


def test_before_kafka_is_connected_the_event_goes_to_the_outbox(h):
    topic = plain_topic(h)
    before = datetime.now(UTC)
    h.publish(topic, {"id": "1"})
    (doc,) = h.db.event_outbox.docs
    assert doc["topic"] == topic and doc["payload"] == {"id": "1"}
    assert doc["attempts"] == 0
    assert before <= doc["created_at"] <= datetime.now(UTC)
    assert doc["next_attempt_at"] == doc["created_at"]
    assert "expires_at" not in doc  # no retention for this topic: kept until sent


def test_a_queued_event_expires_with_its_topics_retention(h):
    topic = retained_topic(h)
    h.publish(topic, {"code": "123456"})
    (doc,) = h.db.event_outbox.docs
    ms = int(h.topics[topic]["retention.ms"])
    assert doc["expires_at"] - doc["created_at"] == timedelta(milliseconds=ms)


def test_a_failed_send_goes_to_the_outbox(h):
    h.connected().kafka.fail = True
    h.publish("thing.created", {"id": "1"})
    assert h.kafka.sent == []
    assert [d["topic"] for d in h.db.event_outbox.docs] == ["thing.created"]


def test_a_send_kafka_doesnt_acknowledge_in_time_goes_to_the_outbox(h):
    h.connected().kafka.hang = True
    h.publish("thing.created", {"id": "1"})
    assert [d["topic"] for d in h.db.event_outbox.docs] == ["thing.created"]


def test_publish_never_raises_even_when_the_outbox_fails_too(h):
    h.connected().kafka.fail = True
    h.db.event_outbox.fail_insert = True
    h.publish("thing.created", {"id": "1"})  # no exception: the change was saved


# drain_once


def queue(h, *ids, age=timedelta(minutes=5)):
    now = datetime.now(UTC)
    for i, n in enumerate(ids):
        created = now - age + timedelta(seconds=i)
        h.db.event_outbox.docs.append(
            {
                "_id": n,
                "topic": "thing.created",
                "payload": {"id": n},
                "created_at": created,
                "next_attempt_at": created,
                "attempts": 0,
            }
        )


def test_drain_does_nothing_before_kafka_is_connected(h):
    queue(h, 1)
    assert h.drain_once() == 0
    assert len(h.db.event_outbox.docs) == 1


def test_drain_sends_oldest_first_and_deletes_what_it_sent(h):
    queue(h, 2, 1)  # 2 was queued first
    h.connected()
    assert h.drain_once() == 2
    assert [p["id"] for _, p in h.kafka.sent] == [2, 1]
    assert h.db.event_outbox.docs == []


def test_drain_stops_at_the_first_failure_and_leases_that_entry(h):
    queue(h, 1, 2)
    h.connected().kafka.fail = True
    start = datetime.now(UTC)
    assert h.drain_once() == 0
    first, second = sorted(h.db.event_outbox.docs, key=lambda d: d["created_at"])
    assert first["attempts"] == 1
    lease = first["next_attempt_at"] - start
    assert timedelta(seconds=59) <= lease <= timedelta(seconds=61)
    assert second["attempts"] == 0  # not tried
    # The leased entry isn't tried again until its lease ends.
    h.kafka.fail = False
    assert h.drain_once() == 1
    assert [p["id"] for _, p in h.kafka.sent] == [2]


# connecting, topics, stopping


def test_start_retries_in_the_background_and_stop_ends_it(h, monkeypatch):
    import techlearn_common.events as events

    starts = []

    class Unreachable:
        def __init__(self, **kwargs):
            starts.append(kwargs["bootstrap_servers"])

        async def start(self):
            raise OSError("no broker")

        async def stop(self):
            pass

    real_sleep = asyncio.sleep

    async def no_wait(_):
        await real_sleep(0)

    monkeypatch.setattr(events, "AIOKafkaProducer", Unreachable)
    monkeypatch.setattr(events.asyncio, "sleep", no_wait)

    async def go():
        await h.ev.start()  # returns at once: the service doesn't wait for Kafka
        for _ in range(20):
            await no_wait(0)
        assert len(starts) > 1  # kept retrying
        await h.ev.stop()

    run(go())
    assert not h.ev._ready and h.ev._tasks == []
    assert set(starts) == {h.ev.bootstrap_servers}


def test_once_connected_it_creates_missing_topics_and_updates_the_others(
    h, monkeypatch
):
    import techlearn_common.events as events

    if not h.topics:
        pytest.skip("this service creates no topics itself")
    calls = {}
    existing = [t for t, cfg in h.topics.items() if cfg][:1]

    class Admin:
        def __init__(self, **kwargs):
            pass

        async def start(self):
            pass

        async def list_topics(self):
            return existing

        async def create_topics(self, topics):
            calls["create"] = {t.name: t.topic_configs or {} for t in topics}

        async def alter_configs(self, resources):
            calls["alter"] = {r.name: r.configs for r in resources}

        async def close(self):
            calls["closed"] = True

    class Connects:
        def __init__(self, **kwargs):
            pass

        async def start(self):
            pass

    monkeypatch.setattr(events, "AIOKafkaAdminClient", Admin)
    monkeypatch.setattr(events, "AIOKafkaProducer", Connects)
    run(h.ev._connect())
    assert h.ev._ready
    assert calls["create"] == {
        t: cfg for t, cfg in h.topics.items() if t not in existing
    }
    assert calls.get("alter", {}) == {t: h.topics[t] for t in existing}
    assert calls["closed"]


def test_stop_stops_the_kafka_producer(h):
    h.connected()
    run(h.ev.stop())
    assert h.kafka.stopped and not h.ev._ready
