"""Kafka producer with a fallback outbox. The same file is copied into every
service that publishes events; only ENSURE_TOPICS differs between the copies.

publish() is called after a database write has succeeded, so it never raises:
a change that was saved must not answer 500 (TAD RISK-14).

- It sends the event and waits for Kafka's acknowledgement, for at most
  SEND_TIMEOUT seconds.
- If Kafka can't take it (down, slow, or not connected yet), the event goes into
  the `event_outbox` collection instead.
- A background task in every worker sends what is in the outbox once Kafka is
  back. Each entry is leased before it is sent, so two workers never send the
  same entry at the same time. An entry can still arrive twice if a worker dies
  between sending and deleting it; consumers must tolerate that.

The service starts without waiting for Kafka; the producer connects in the
background and keeps retrying.
"""
import asyncio
import json
import logging
from datetime import datetime, timedelta, timezone

from aiokafka import AIOKafkaProducer
from aiokafka.admin import AIOKafkaAdminClient, NewTopic
from aiokafka.admin.config_resource import ConfigResource, ConfigResourceType

from config import settings
from db.mongodb import get_db

log = logging.getLogger("kafka.producer")

# Topics this service creates with explicit settings, as {topic: {config: value}}.
# Other topics are created by the broker on first use, with its defaults.
ENSURE_TOPICS: dict[str, dict[str, str]] = {
    "user.created": {},
    "user.updated": {},
    "user.deleted": {},
    "user.invited": {},
    # E-mail events carry addresses and invitation links: one day is enough for
    # notif-svc to catch up after an outage (TAD RISK-11).
    "email.user_created": {"retention.ms": str(24 * 60 * 60 * 1000)},
    "email.user_invited": {"retention.ms": str(24 * 60 * 60 * 1000)},
}

SEND_TIMEOUT = 5          # seconds to wait for Kafka's acknowledgement
DRAIN_INTERVAL = 15       # seconds between outbox passes
LEASE = timedelta(seconds=60)

_producer: AIOKafkaProducer | None = None
_ready = False
_tasks: list[asyncio.Task] = []


def _serialize(value) -> bytes:
    return json.dumps(value, default=str).encode()


async def _ensure_topics() -> None:
    if not ENSURE_TOPICS:
        return
    admin = AIOKafkaAdminClient(bootstrap_servers=settings.kafka_bootstrap_servers)
    await admin.start()
    try:
        existing = set(await admin.list_topics())
        missing = [
            NewTopic(name=t, num_partitions=1, replication_factor=1, topic_configs=cfg or None)
            for t, cfg in ENSURE_TOPICS.items() if t not in existing
        ]
        if missing:
            await admin.create_topics(missing)
        present = [
            ConfigResource(ConfigResourceType.TOPIC, t, configs=cfg)
            for t, cfg in ENSURE_TOPICS.items() if cfg and t in existing
        ]
        if present:
            await admin.alter_configs(present)
    finally:
        await admin.close()


async def _connect() -> None:
    global _producer, _ready
    delay = 1
    while True:
        producer = AIOKafkaProducer(
            bootstrap_servers=settings.kafka_bootstrap_servers,
            value_serializer=_serialize,
        )
        try:
            await producer.start()
        except Exception as exc:
            log.warning("kafka_producer_unavailable error=%r retry_in=%ss", exc, delay)
            try:
                await producer.stop()
            except Exception:
                pass
            await asyncio.sleep(delay)
            delay = min(delay * 2, 30)
            continue
        _producer, _ready = producer, True
        log.info("kafka_producer_connected")
        try:
            await _ensure_topics()
        except Exception as exc:
            log.warning("kafka_ensure_topics_failed error=%r", exc)
        return


async def start() -> None:
    _tasks.append(asyncio.create_task(_connect()))
    _tasks.append(asyncio.create_task(_drain_forever()))


async def stop() -> None:
    global _ready
    for task in _tasks:
        task.cancel()
    _tasks.clear()
    _ready = False
    if _producer:
        await _producer.stop()


async def _send(topic: str, payload: dict) -> bool:
    if not _ready:
        return False
    try:
        await asyncio.wait_for(_producer.send_and_wait(topic, payload), SEND_TIMEOUT)
        return True
    except Exception as exc:
        log.warning("kafka_send_failed topic=%s error=%r", topic, exc)
        return False


async def publish(topic: str, payload: dict) -> None:
    """Send an event; if Kafka can't take it now, queue it in the outbox."""
    if await _send(topic, payload):
        return
    now = datetime.now(timezone.utc)
    entry = {
        "topic": topic,
        "payload": payload,
        "created_at": now,
        "next_attempt_at": now,
        "attempts": 0,
    }
    # Keep a queued event no longer than Kafka would keep it. E-mail events
    # carry one-time codes and invitation links (DATA-22); a TTL index on
    # expires_at removes them.
    retention_ms = ENSURE_TOPICS.get(topic, {}).get("retention.ms")
    if retention_ms:
        entry["expires_at"] = now + timedelta(milliseconds=int(retention_ms))
    try:
        await get_db().event_outbox.insert_one(entry)
        log.warning("kafka_event_queued topic=%s", topic)
    except Exception as exc:
        # Kafka and MongoDB both failing: nothing left to keep the event in.
        log.error("kafka_publish_failed topic=%s error=%r", topic, exc)


async def drain_once() -> int:
    """Send queued events, oldest first. Stops at the first failure."""
    if not _ready:
        return 0
    db = get_db()
    sent = 0
    while True:
        now = datetime.now(timezone.utc)
        entry = await db.event_outbox.find_one_and_update(
            {"next_attempt_at": {"$lte": now}},
            {"$set": {"next_attempt_at": now + LEASE}, "$inc": {"attempts": 1}},
            sort=[("created_at", 1)],
        )
        if entry is None:
            return sent
        if not await _send(entry["topic"], entry["payload"]):
            return sent   # still unhealthy; the lease brings it back later
        await db.event_outbox.delete_one({"_id": entry["_id"]})
        sent += 1


async def _drain_forever() -> None:
    while True:
        await asyncio.sleep(DRAIN_INTERVAL)
        try:
            sent = await drain_once()
            if sent:
                log.info("kafka_outbox_drained sent=%s", sent)
        except Exception as exc:
            log.warning("kafka_outbox_drain_failed error=%r", exc)
