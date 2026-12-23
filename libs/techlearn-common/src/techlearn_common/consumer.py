"""The Kafka consumer of every service that handles events (ADR-0028).

- The service starts without waiting for Kafka; the consumer connects when
  Kafka does and reconnects after an error (TAD section 13.2).
- Offsets are committed after each message is handled, so an event is handled
  at least once. Handlers must tolerate seeing an event twice.
- A failing handler is retried; if it still fails, the event is written to the
  `event_dead_letters` collection rather than skipped silently (TAD RISK-14),
  without its secret fields. Dead letters expire after 30 days (DATA-22).

A service's `kafka/consumer.py` makes one EventConsumer with its topics and its
handler, and exposes start and stop.
"""

import asyncio
import contextlib
import json
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime

import structlog
from aiokafka import AIOKafkaConsumer

log = structlog.get_logger("kafka.consumer")

Handler = Callable[[str, dict], Awaitable[None]]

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


class EventConsumer:
    RETRY_DELAYS = (1, 5, 15)  # seconds before each retry

    def __init__(
        self,
        bootstrap_servers: str,
        get_db: Callable,
        group_id: str,
        topics: list[str],
        handler: Handler,
    ):
        """`handler` gets the topic and the event's payload. `get_db` is called
        when a dead letter is written, so it may be the service's own, before
        the database is connected."""
        self.bootstrap_servers = bootstrap_servers
        self.get_db = get_db
        self.group_id = group_id
        self.topics = topics
        self.handler = handler
        self._task: asyncio.Task | None = None

    async def start(self) -> None:
        self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()

    async def _handle(self, msg) -> None:
        try:
            payload = json.loads(msg.value)
        except Exception:
            log.error("kafka_bad_message", topic=msg.topic, offset=msg.offset)
            return
        error: Exception | None = None
        for delay in (0, *self.RETRY_DELAYS):
            if delay:
                await asyncio.sleep(delay)
            try:
                await self.handler(msg.topic, payload)
                return
            except Exception as exc:
                error = exc
                log.warning(
                    "kafka_handler_error",
                    topic=msg.topic,
                    offset=msg.offset,
                    error=repr(exc),
                )
        log.error(
            "kafka_handler_gave_up",
            topic=msg.topic,
            offset=msg.offset,
            error=repr(error),
        )
        try:
            await self.get_db().event_dead_letters.insert_one(
                {
                    "group_id": self.group_id,
                    "topic": msg.topic,
                    "partition": msg.partition,
                    "offset": msg.offset,
                    "payload": _redact(payload),
                    "error": str(error),
                    "failed_at": datetime.now(UTC),
                }
            )
        except Exception as exc:
            log.error("kafka_dead_letter_failed", topic=msg.topic, error=repr(exc))

    async def _run(self) -> None:
        delay = 1
        while True:
            consumer = AIOKafkaConsumer(
                *self.topics,
                bootstrap_servers=self.bootstrap_servers,
                group_id=self.group_id,
                auto_offset_reset="earliest",
                enable_auto_commit=False,
            )
            try:
                await consumer.start()
            except Exception as exc:
                log.warning(
                    "kafka_consumer_unavailable",
                    group=self.group_id,
                    error=repr(exc),
                    retry_in=delay,
                )
                with contextlib.suppress(Exception):
                    await consumer.stop()
                await asyncio.sleep(delay)
                delay = min(delay * 2, 30)
                continue
            delay = 1
            log.info(
                "kafka_consumer_connected", group=self.group_id, topics=self.topics
            )
            try:
                async for msg in consumer:
                    await self._handle(msg)
                    await consumer.commit()
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                log.warning(
                    "kafka_consumer_error", group=self.group_id, error=repr(exc)
                )
                await asyncio.sleep(1)
            finally:
                with contextlib.suppress(Exception):
                    await consumer.stop()
