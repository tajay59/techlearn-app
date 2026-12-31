# pyright: strict
# pyright: reportMissingTypeStubs=false
# (aiokafka has annotations, but isn't marked as typed: PEP 561)
"""The Kafka producer every publishing service uses, with a fallback outbox
(TAD RISK-14, ADR-0028).

publish() is called after a database write has succeeded, so it never raises:
a change that was saved must not answer 500.

- It sends the event and waits for Kafka's acknowledgement, for at most
  SEND_TIMEOUT seconds.
- If Kafka can't take it (down, slow, or not connected yet), the event goes into
  the `event_outbox` collection instead.
- A background task in every worker sends what is in the outbox once Kafka is
  back. Each entry is leased before it is sent, so two workers never send the
  same entry at the same time. An entry can still arrive twice, if a worker dies
  between sending and deleting it, or if Kafka stored an event but was too slow
  to say so. Every event has an `event_id`, by which consumers drop repeats
  (techlearn_common.event_fields).

The service starts without waiting for Kafka; the producer connects in the
background and keeps retrying. A service's `kafka/producer.py` makes one
EventProducer with its own topics and exposes start, stop, publish and
drain_once.
"""

import asyncio
import json
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any, Protocol

import structlog
from aiokafka import AIOKafkaProducer
from aiokafka.admin import AIOKafkaAdminClient, NewTopic
from aiokafka.admin.config_resource import ConfigResource, ConfigResourceType

from techlearn_common.event_fields import event_key, with_event_fields
from techlearn_common.kafka import connection
from techlearn_common.times import json_default

if TYPE_CHECKING:  # PyMongo comes with the `mongo` extra, not with `kafka`
    from techlearn_common.mongo import Database, Document

log = structlog.get_logger("kafka.producer")


class _Sender(Protocol):
    """What this uses of a connected AIOKafkaProducer, whose own `send_and_wait`
    says nothing about its parameters."""

    async def send_and_wait(
        self, topic: str, value: Any, /, *, key: bytes | None
    ) -> object: ...
    async def stop(self) -> None: ...


def _serialize(value: Any) -> bytes:
    return json.dumps(value, default=json_default).encode()


class EventProducer:
    SEND_TIMEOUT: float = 5  # seconds to wait for Kafka's acknowledgement
    DRAIN_INTERVAL = 15  # seconds between outbox passes
    LEASE = timedelta(seconds=60)

    def __init__(
        self,
        bootstrap_servers: str,
        get_db: Callable[[], Database],
        ensure_topics: dict[str, dict[str, str]] | None = None,
        *,
        username: str = "",
        password: str = "",
    ):
        """`get_db` is called when the outbox is needed, so it may be the
        service's own, before the database is connected. `ensure_topics` holds
        the topics this service creates with explicit settings, as
        {topic: {config: value}}; other topics are created by the broker on
        first use, with its defaults. `username` and `password` sign in to
        Kafka (ADR-0033)."""
        self.bootstrap_servers = bootstrap_servers
        self._connection = connection(bootstrap_servers, username, password)
        self.get_db = get_db
        self.ensure_topics = ensure_topics if ensure_topics is not None else {}
        self._producer: _Sender | None = None
        self._ready = False
        self._tasks: list[asyncio.Task[None]] = []

    async def _ensure_topics(self) -> None:
        if not self.ensure_topics:
            return
        admin = AIOKafkaAdminClient(**self._connection)
        await admin.start()
        try:
            existing = set(await admin.list_topics())
            missing = [
                NewTopic(
                    name=t,
                    num_partitions=1,
                    replication_factor=1,
                    topic_configs=cfg or None,
                )
                for t, cfg in self.ensure_topics.items()
                if t not in existing
            ]
            if missing:
                await admin.create_topics(missing)
            present = [
                ConfigResource(ConfigResourceType.TOPIC, t, configs=cfg)
                for t, cfg in self.ensure_topics.items()
                if cfg and t in existing
            ]
            if present:
                await admin.alter_configs(present)
        finally:
            await admin.close()

    async def _connect(self) -> None:
        delay = 1
        while True:
            producer = AIOKafkaProducer(
                **self._connection,
                value_serializer=_serialize,
            )
            try:
                await producer.start()
            except Exception as exc:
                log.warning(
                    "kafka_producer_unavailable", error=repr(exc), retry_in=delay
                )
                try:
                    await producer.stop()
                except Exception:
                    pass
                await asyncio.sleep(delay)
                delay = min(delay * 2, 30)
                continue
            self._producer, self._ready = producer, True
            log.info("kafka_producer_connected")
            try:
                await self._ensure_topics()
            except Exception as exc:
                log.warning("kafka_ensure_topics_failed", error=repr(exc))
            return

    async def start(self) -> None:
        self._tasks.append(asyncio.create_task(self._connect()))
        self._tasks.append(asyncio.create_task(self._drain_forever()))

    async def stop(self) -> None:
        for task in self._tasks:
            task.cancel()
        self._tasks.clear()
        self._ready = False
        if self._producer:
            await self._producer.stop()

    async def _send(self, topic: str, payload: dict[str, Any]) -> bool:
        if not self._ready or self._producer is None:
            return False
        try:
            await asyncio.wait_for(
                self._producer.send_and_wait(
                    topic, payload, key=event_key(topic, payload)
                ),
                self.SEND_TIMEOUT,
            )
            return True
        except Exception as exc:
            log.warning("kafka_send_failed", topic=topic, error=repr(exc))
            return False

    async def publish(self, topic: str, payload: dict[str, Any]) -> None:
        """Send an event; if Kafka can't take it now, queue it in the outbox."""
        payload = with_event_fields(payload)
        if await self._send(topic, payload):
            return
        now = datetime.now(UTC)
        entry: Document = {
            "topic": topic,
            "payload": payload,
            "created_at": now,
            "next_attempt_at": now,
            "attempts": 0,
        }
        # Keep a queued event no longer than Kafka would keep it. E-mail events
        # carry one-time codes and invitation links (DATA-22); a TTL index on
        # expires_at removes them.
        retention_ms = self.ensure_topics.get(topic, {}).get("retention.ms")
        if retention_ms:
            entry["expires_at"] = now + timedelta(milliseconds=int(retention_ms))
        try:
            await self.get_db().event_outbox.insert_one(entry)
            log.warning("kafka_event_queued", topic=topic)
        except Exception as exc:
            # Kafka and MongoDB both failing: nothing left to keep the event in.
            log.error("kafka_publish_failed", topic=topic, error=repr(exc))

    async def drain_once(self) -> int:
        """Send queued events, oldest first. Stops at the first failure."""
        if not self._ready:
            return 0
        db = self.get_db()
        sent = 0
        while True:
            now = datetime.now(UTC)
            entry = await db.event_outbox.find_one_and_update(
                {"next_attempt_at": {"$lte": now}},
                {
                    "$set": {"next_attempt_at": now + self.LEASE},
                    "$inc": {"attempts": 1},
                },
                sort=[("created_at", 1)],
            )
            if entry is None:
                return sent
            if not await self._send(entry["topic"], entry["payload"]):
                return sent  # still unhealthy; the lease brings it back later
            await db.event_outbox.delete_one({"_id": entry["_id"]})
            sent += 1

    async def _drain_forever(self) -> None:
        while True:
            await asyncio.sleep(self.DRAIN_INTERVAL)
            try:
                sent = await self.drain_once()
                if sent:
                    log.info("kafka_outbox_drained", sent=sent)
            except Exception as exc:
                log.warning("kafka_outbox_drain_failed", error=repr(exc))
