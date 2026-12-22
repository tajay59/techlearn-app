"""Sends account e-mail from Kafka events (ADR-0017), through kafka/runner.py:
the service starts without waiting for Kafka, and a failed send is retried,
then kept in event_dead_letters.

email_logs records the type, the recipient and the outcome of each send, never
the event itself: OTP events carry valid codes and invitation events carry
sign-up links (TAD RISK-11). When an account is deleted, the records of the
e-mails sent to its address go too (DATA_SCHEMA 13.3).
"""

import asyncio
import logging
from datetime import UTC, datetime

import handlers
from db.mongodb import get_db
from kafka.runner import start_consumer

logger = logging.getLogger(__name__)

TOPICS = [
    "email.otp",
    "email.user_created",
    "email.user_invited",
    "email.account_notice",
    "user.deleted",
]

_HANDLER_MAP = {
    "email.otp": handlers.handle_otp,
    "email.user_created": handlers.handle_user_created,
    "email.user_invited": handlers.handle_user_invited,
    "email.account_notice": handlers.handle_account_notice,
}

_task: asyncio.Task | None = None


async def _forget(payload: dict) -> None:
    """Remove what is kept about a deleted person's address: the record of
    each e-mail, and the events of e-mails that failed. Safe to repeat."""
    email = payload.get("email")
    if not email:  # an event from before user.deleted carried the address
        return
    db = get_db()
    await db.email_logs.delete_many({"to": email})
    await db.event_dead_letters.delete_many({"payload.email": email})


async def _process(topic: str, payload: dict) -> None:
    if topic == "user.deleted":
        await _forget(payload)
        return
    handler = _HANDLER_MAP.get(topic)
    if not handler:
        logger.warning("notif-svc: no handler for topic %s", topic)
        return
    db = get_db()
    result = await db.email_logs.insert_one(
        {
            "topic": topic,
            "to": payload.get("email"),
            "status": "pending",
            "sent_at": None,
            "error": None,
            "created_at": datetime.now(UTC),
        }
    )
    try:
        extra = await handler(payload)
    except Exception as exc:
        await db.email_logs.update_one(
            {"_id": result.inserted_id},
            {"$set": {"status": "error", "error": str(exc)}},
        )
        raise  # the runner retries, then keeps it in event_dead_letters
    await db.email_logs.update_one(
        {"_id": result.inserted_id},
        {"$set": {"status": "sent", "sent_at": datetime.now(UTC), **extra}},
    )
    logger.info("notif-svc: sent %s", topic)


async def start() -> None:
    global _task
    _task = start_consumer(TOPICS, "notif-svc", _process)


async def stop() -> None:
    if _task:
        _task.cancel()
