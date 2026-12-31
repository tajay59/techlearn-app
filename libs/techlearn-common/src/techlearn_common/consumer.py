# pyright: strict
# pyright: reportMissingTypeStubs=false
# (aiokafka has annotations, but isn't marked as typed: PEP 561)
"""The Kafka consumer of every service that handles events (ADR-0028).

- The service starts without waiting for Kafka; the consumer connects when
  Kafka does and reconnects after an error (TAD section 13.2).
- Offsets are committed after each message is handled, so an event is delivered
  at least once. The IDs of handled events are kept in the `handled_events`
  collection, and an event that comes again is dropped. A repeat can still get
  through, if the service stops between handling an event and keeping its ID or
  if the database fails then: handlers must tolerate it.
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
from typing import TYPE_CHECKING, Any

import structlog
from aiokafka import AIOKafkaConsumer, ConsumerRecord

from techlearn_common.kafka import connection
from techlearn_common.narrow import is_dict, is_list

if TYPE_CHECKING:  # PyMongo comes with the `mongo` extra, not with `kafka`
    from techlearn_common.mongo import Database

log = structlog.get_logger("kafka.consumer")

Handler = Callable[[str, dict[str, Any]], Awaitable[None]]

# Never written to the dead letters: one-time codes and invitation links stay
# usable after the event fails (DATA-22).
SECRET_FIELDS = {"otp", "invite_token", "token", "password"}


def _redact(value: Any) -> Any:
    if is_dict(value):
        return {
            k: "[redacted]" if k in SECRET_FIELDS else _redact(v)
            for k, v in value.items()
        }
    if is_list(value):
        return [_redact(v) for v in value]
    return value


def _event_id(payload: Any) -> str | None:
    """None for an event from before events had IDs: it is always handled."""
    event_id = payload.get("event_id") if is_dict(payload) else None
    return event_id if isinstance(event_id, str) and event_id else None


class EventConsumer:
    RETRY_DELAYS = (1, 5, 15)  # seconds before each retry

    def __init__(
        self,
        bootstrap_servers: str,
        get_db: Callable[[], Database],
        group_id: str,
        topics: list[str],
        handler: Handler,
        *,
        username: str = "",
        password: str = "",
    ):
        """`handler` gets the topic and the event's payload. `get_db` is called
        when an event arrives, so it may be the service's own, before the
        database is connected. `username` and `password` sign in to Kafka
        (ADR-0033)."""
        self.bootstrap_servers = bootstrap_servers
        self._connection = connection(bootstrap_servers, username, password)
        self.get_db = get_db
        self.group_id = group_id
        self.topics = topics
        self.handler = handler
        self._task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()

    async def _already_handled(self, event_id: str) -> bool:
        try:
            seen = await self.get_db().handled_events.find_one(
                {"_id": f"{self.group_id}:{event_id}"}
            )
        except Exception as exc:
            # Better twice than never.
            log.warning("kafka_handled_lookup_failed", error=repr(exc))
            return False
        return seen is not None

    async def _keep_handled(self, event_id: str) -> None:
        try:
            await self.get_db().handled_events.update_one(
                {"_id": f"{self.group_id}:{event_id}"},
                {"$set": {"handled_at": datetime.now(UTC)}},
                upsert=True,
            )
        except Exception as exc:
            log.warning("kafka_handled_not_kept", error=repr(exc))

    async def _handle(self, msg: ConsumerRecord[bytes, bytes]) -> None:
        try:
            payload = json.loads(msg.value or b"")
        except Exception:
            log.error("kafka_bad_message", topic=msg.topic, offset=msg.offset)
            return
        event_id = _event_id(payload)
        if event_id and await self._already_handled(event_id):
            log.info("kafka_repeat_dropped", topic=msg.topic, event_id=event_id)
            return
        error: Exception | None = None
        for delay in (0, *self.RETRY_DELAYS):
            if delay:
                await asyncio.sleep(delay)
            try:
                await self.handler(msg.topic, payload)
                break
            except Exception as exc:
                error = exc
                log.warning(
                    "kafka_handler_error",
                    topic=msg.topic,
                    offset=msg.offset,
                    error=repr(exc),
                )
        else:
            await self._give_up(msg, payload, error)
            return
        if event_id:
            await self._keep_handled(event_id)

    async def _give_up(
        self,
        msg: ConsumerRecord[bytes, bytes],
        payload: Any,
        error: Exception | None,
    ) -> None:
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
                **self._connection,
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
                # aiokafka doesn't say what its records hold, nor what commit() takes.
                msg: ConsumerRecord[bytes, bytes]
                async for msg in consumer:  # pyright: ignore[reportUnknownVariableType]
                    await self._handle(msg)
                    await consumer.commit()  # pyright: ignore[reportUnknownMemberType]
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
