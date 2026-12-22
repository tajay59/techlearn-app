"""Runs a Kafka consumer in the background. The same file is copied into every
service that consumes events.

- The service starts without waiting for Kafka; the consumer connects when
  Kafka does and reconnects after an error (TAD section 13.2).
- Offsets are committed after each message is handled, so an event is handled
  at least once. Handlers must tolerate seeing an event twice.
- A failing handler is retried; if it still fails, the event is written to the
  `event_dead_letters` collection rather than skipped silently (TAD RISK-14),
  without its secret fields. Dead letters expire after 30 days (DATA-22).
"""

import asyncio
import contextlib
import json
import logging
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime

from aiokafka import AIOKafkaConsumer

from config import settings
from db.mongodb import get_db

log = logging.getLogger("kafka.consumer")

Handler = Callable[[str, dict], Awaitable[None]]
RETRY_DELAYS = (1, 5, 15)  # seconds before each retry

# Never written to the dead letters: one-time codes and invitation links stay
# usable after the event fails (DATA-22).
SECRET_FIELDS = {"otp", "invite_token", "token", "password"}


def _redact(value):
    if isinstance(value, dict):
        return {
            k: "[redacted]" if k in SECRET_FIELDS else _redact(v)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [_redact(v) for v in value]
    return value


async def _handle(group_id: str, msg, handler: Handler) -> None:
    try:
        payload = json.loads(msg.value)
    except Exception:
        log.error("kafka_bad_message topic=%s offset=%s", msg.topic, msg.offset)
        return
    error: Exception | None = None
    for delay in (0, *RETRY_DELAYS):
        if delay:
            await asyncio.sleep(delay)
        try:
            await handler(msg.topic, payload)
            return
        except Exception as exc:
            error = exc
            log.warning(
                "kafka_handler_error topic=%s offset=%s error=%r",
                msg.topic,
                msg.offset,
                exc,
            )
    log.error(
        "kafka_handler_gave_up topic=%s offset=%s error=%r",
        msg.topic,
        msg.offset,
        error,
    )
    try:
        await get_db().event_dead_letters.insert_one(
            {
                "group_id": group_id,
                "topic": msg.topic,
                "partition": msg.partition,
                "offset": msg.offset,
                "payload": _redact(payload),
                "error": str(error),
                "failed_at": datetime.now(UTC),
            }
        )
    except Exception as exc:
        log.error("kafka_dead_letter_failed topic=%s error=%r", msg.topic, exc)


async def _run(topics: list[str], group_id: str, handler: Handler) -> None:
    delay = 1
    while True:
        consumer = AIOKafkaConsumer(
            *topics,
            bootstrap_servers=settings.kafka_bootstrap_servers,
            group_id=group_id,
            auto_offset_reset="earliest",
            enable_auto_commit=False,
        )
        try:
            await consumer.start()
        except Exception as exc:
            log.warning(
                "kafka_consumer_unavailable group=%s error=%r retry_in=%ss",
                group_id,
                exc,
                delay,
            )
            with contextlib.suppress(Exception):
                await consumer.stop()
            await asyncio.sleep(delay)
            delay = min(delay * 2, 30)
            continue
        delay = 1
        log.info("kafka_consumer_connected group=%s topics=%s", group_id, topics)
        try:
            async for msg in consumer:
                await _handle(group_id, msg, handler)
                await consumer.commit()
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            log.warning("kafka_consumer_error group=%s error=%r", group_id, exc)
            await asyncio.sleep(1)
        finally:
            with contextlib.suppress(Exception):
                await consumer.stop()


def start_consumer(topics: list[str], group_id: str, handler: Handler) -> asyncio.Task:
    return asyncio.create_task(_run(topics, group_id, handler))
