"""The Kafka consumer (techlearn_common.consumer, TAD RISK-14).

These pin what the copied `kafka/runner.py` files did. With TL_IMPL=service,
run from a service's folder, they test that service's `kafka/consumer.py`, with
its own topics; a service without one skips them. No Kafka or MongoDB is
needed: both are stand-ins.
"""

import asyncio
import importlib
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

SERVICE = os.environ.get("TL_IMPL") == "service"
if SERVICE:
    pytest.importorskip("aiokafka")  # a service without the kafka extra skips these

from aiokafka import ConsumerRecord  # noqa: E402

import techlearn_common.consumer as module  # noqa: E402
from techlearn_common.consumer import EventConsumer  # noqa: E402


class DeadLetters:
    def __init__(self):
        self.docs = []
        self.fail = False

    async def insert_one(self, doc):
        if self.fail:
            raise RuntimeError("database down")
        self.docs.append(doc)


class HandledEvents:
    def __init__(self):
        self.docs = {}
        self.fail = False

    async def find_one(self, filt):
        if self.fail:
            raise RuntimeError("database down")
        return self.docs.get(filt["_id"])

    async def update_one(self, filt, update, upsert):
        if self.fail:
            raise RuntimeError("database down")
        assert upsert
        self.docs[filt["_id"]] = update["$set"]


class Harness:
    """One consumer under test, with a handler, a clock and a database of ours."""

    def __init__(self, ev: EventConsumer, monkeypatch):
        self.ev = ev
        self.handled = []
        self.failures = 0  # how many calls of the handler fail, from the first
        self.slept = []
        self.letters = DeadLetters()
        self.kept = HandledEvents()
        monkeypatch.setattr(ev, "handler", self._handler)
        monkeypatch.setattr(
            ev,
            "get_db",
            lambda: SimpleNamespace(
                event_dead_letters=self.letters, handled_events=self.kept
            ),
        )
        real_sleep = asyncio.sleep

        async def sleep(seconds):
            self.slept.append(seconds)
            await real_sleep(0)

        monkeypatch.setattr(module.asyncio, "sleep", sleep)

    async def _handler(self, topic, payload):
        self.handled.append((topic, payload))
        if len(self.handled) <= self.failures:
            raise ValueError("no luck")

    def handle(self, payload, value=None):
        msg = message(payload, value, topic=self.ev.topics[0])
        asyncio.run(self.ev._handle(msg))


def message(payload=None, value=None, topic="thing.created", offset=7):
    value = json.dumps(payload).encode() if value is None else value
    return ConsumerRecord(
        topic=topic,
        partition=0,
        offset=offset,
        timestamp=0,
        timestamp_type=0,
        key=None,
        value=value,
        checksum=None,
        serialized_key_size=-1,
        serialized_value_size=len(value),
        headers=(),
    )


@pytest.fixture
def h(monkeypatch):
    if SERVICE:
        if not Path("kafka/consumer.py").is_file():
            pytest.skip("this service doesn't consume events")
        # The service's own module, from its folder.
        ev = importlib.import_module("kafka.consumer").events
    else:

        async def nothing(_topic, _payload):
            pass

        ev = EventConsumer(
            "127.0.0.1:1",
            lambda: pytest.fail("the real database was asked for"),
            "thing-svc",
            ["thing.created"],
            nothing,
        )
    yield Harness(ev, monkeypatch)
    ev._task = None


# one message


def test_the_handler_gets_the_topic_and_the_payload(h):
    h.handle({"id": "1"})
    assert h.handled == [(h.ev.topics[0], {"id": "1"})]
    assert h.slept == [] and h.letters.docs == []


def test_a_failing_handler_is_tried_again_after_1_5_and_15_seconds(h):
    h.failures = 3
    h.handle({"id": "1"})
    assert len(h.handled) == 4
    assert h.slept == [1, 5, 15]
    assert h.letters.docs == []  # the last try worked


def test_an_event_that_keeps_failing_becomes_a_dead_letter_without_secrets(h):
    h.failures = 99
    before = datetime.now(UTC)
    h.handle({"id": "1", "otp": "123456", "more": [{"invite_token": "t", "n": 2}]})
    assert len(h.handled) == 4
    # The handler had the real values.
    assert h.handled[0][1]["otp"] == "123456"
    (letter,) = h.letters.docs
    assert before <= letter.pop("failed_at") <= datetime.now(UTC)
    assert letter == {
        "group_id": h.ev.group_id,
        "topic": h.ev.topics[0],
        "partition": 0,
        "offset": 7,
        "payload": {
            "id": "1",
            "otp": "[redacted]",
            "more": [{"invite_token": "[redacted]", "n": 2}],
        },
        "error": "no luck",
    }


def test_a_message_that_isnt_json_is_skipped(h):
    h.handle(None, value=b"not json")
    assert h.handled == [] and h.letters.docs == []


def test_a_dead_letter_that_cant_be_written_stops_nothing(h):
    h.failures = 99
    h.letters.fail = True
    h.handle({"id": "1"})  # no exception: the consumer goes on


# repeats (decision A-3)


def test_an_event_that_comes_again_is_dropped(h):
    before = datetime.now(UTC)
    h.handle({"id": "1", "event_id": "e1"})
    h.handle({"id": "1", "event_id": "e1"})
    h.handle({"id": "1", "event_id": "e2"})  # another event with the same content
    assert [p["event_id"] for _, p in h.handled] == ["e1", "e2"]
    # Kept per consumer group: other services handle the same event too.
    assert list(h.kept.docs) == [f"{h.ev.group_id}:e1", f"{h.ev.group_id}:e2"]
    kept_at = h.kept.docs[f"{h.ev.group_id}:e1"]["handled_at"]
    assert before <= kept_at <= datetime.now(UTC)


@pytest.mark.parametrize("extra", [{}, {"event_id": None}, {"event_id": {"$ne": 1}}])
def test_an_event_without_a_usable_id_is_always_handled(h, extra):
    """Sent before events had IDs: Kafka keeps them for a week."""
    h.handle({"id": "1", **extra})
    h.handle({"id": "1", **extra})
    assert len(h.handled) == 2 and h.kept.docs == {}


def test_an_event_that_failed_is_handled_when_it_comes_again(h):
    h.failures = 4
    h.handle({"event_id": "e1"})
    assert len(h.letters.docs) == 1 and h.kept.docs == {}
    h.handle({"event_id": "e1"})
    assert len(h.handled) == 5 and len(h.kept.docs) == 1


def test_events_are_handled_when_their_ids_cant_be_looked_up_or_kept(h):
    h.kept.fail = True
    h.handle({"event_id": "e1"})
    h.handle({"event_id": "e1"})
    assert len(h.handled) == 2  # better twice than never


# connecting, committing, stopping


class Kafka:
    """Stands in for AIOKafkaConsumer. `plan` says, for each connection in turn,
    what happens: an exception to raise on start, or the messages to deliver
    (an exception among them breaks the connection)."""

    def __init__(self, plan):
        self.plan = list(plan)
        self.made = []
        self.log = []

    def __call__(self, *topics, **options):
        self.made.append((topics, options))
        step = self.plan.pop(0) if self.plan else []
        return Connection(self, step)


class Connection:
    def __init__(self, kafka, step):
        self.kafka, self.step = kafka, step

    async def start(self):
        if isinstance(self.step, Exception):
            raise self.step
        self.kafka.log.append("start")

    async def __aiter__(self):
        for item in self.step:
            if isinstance(item, Exception):
                raise item
            self.kafka.log.append(f"message {item.offset}")
            yield item
        await asyncio.Event().wait()  # connected, and quiet

    async def commit(self):
        self.kafka.log.append("commit")

    async def stop(self):
        self.kafka.log.append("stop")


def run_with(h, monkeypatch, plan, until):
    kafka = Kafka(plan)
    monkeypatch.setattr(module, "AIOKafkaConsumer", kafka)

    async def go():
        await h.ev.start()  # returns at once: the service doesn't wait for Kafka
        async with asyncio.timeout(10):
            while not until(kafka):  # noqa: ASYNC110 - polls the stand-in
                await asyncio.sleep(0)
        await h.ev.stop()
        await asyncio.gather(h.ev._task, return_exceptions=True)
        assert h.ev._task.cancelled()

    asyncio.run(go())
    return kafka


def test_each_message_is_committed_after_it_is_handled(h, monkeypatch):
    messages = [message({"n": 1}, offset=1), message({"n": 2}, offset=2)]
    kafka = run_with(h, monkeypatch, [messages], lambda k: k.log.count("commit") == 2)
    assert kafka.log == [
        "start",
        "message 1",
        "commit",
        "message 2",
        "commit",
        "stop",
    ]
    assert [p["n"] for _, p in h.handled] == [1, 2]
    ((topics, options),) = kafka.made
    assert list(topics) == h.ev.topics
    assert options == {
        "bootstrap_servers": h.ev.bootstrap_servers,
        "group_id": h.ev.group_id,
        "auto_offset_reset": "earliest",
        "enable_auto_commit": False,
    }


def test_it_keeps_trying_until_kafka_answers(h, monkeypatch):
    down = [OSError("no broker")] * 7
    kafka = run_with(
        h, monkeypatch, [*down, [message({"n": 1})]], lambda k: "commit" in k.log
    )
    waits = [s for s in h.slept if s]
    assert waits == [1, 2, 4, 8, 16, 30, 30]
    assert len(kafka.made) == 8


def test_it_connects_again_after_an_error(h, monkeypatch):
    first = [message({"n": 1}, offset=1), OSError("connection lost")]
    second = [message({"n": 2}, offset=2)]
    kafka = run_with(
        h, monkeypatch, [first, second], lambda k: k.log.count("commit") == 2
    )
    assert kafka.log[3:5] == ["stop", "start"]
    assert [p["n"] for _, p in h.handled] == [1, 2]


def test_stop_before_start_is_safe(h):
    asyncio.run(h.ev.stop())


@pytest.mark.skipif(not SERVICE, reason="run from a service's folder")
def test_the_services_module_configures_the_package():
    if not Path("kafka/consumer.py").is_file():
        pytest.skip("this service doesn't consume events")
    settings = importlib.import_module("config").settings
    get_db = importlib.import_module("db.mongodb").get_db
    consumer = importlib.import_module("kafka.consumer")

    ev = consumer.events
    assert isinstance(ev, EventConsumer)
    assert ev.bootstrap_servers == settings.kafka_bootstrap_servers
    assert ev.get_db == get_db
    # The group is what Kafka keeps this service's place under.
    assert ev.group_id == Path.cwd().name
    assert ev.topics is consumer.TOPICS
    assert (consumer.start, consumer.stop) == (ev.start, ev.stop)
