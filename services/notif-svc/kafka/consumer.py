"""Sends account e-mail from Kafka events (ADR-0017), through the shared consumer:
the service starts without waiting for Kafka, and a failed send is retried,
then kept in event_dead_letters.

email_logs records the type, the recipient and the outcome of each send, never
the event itself: OTP events carry valid codes and invitation events carry
sign-up links (TAD RISK-11). When an account is deleted, the records of the
e-mails sent to its address go too (DATA_SCHEMA 13.3), and an e-mail still
waiting for that account is not sent.
"""

from datetime import UTC, datetime

import structlog

import handlers
from config import settings
from db.mongodb import get_db
from techlearn_common.consumer import EventConsumer
from techlearn_common.emails import ANY_CASE, find_by_email

logger = structlog.get_logger()

TOPICS = [
    "email.otp",
    "email.user_invited",
    "email.account_notice",
    "user.deleted",
]

_HANDLER_MAP = {
    "email.otp": handlers.handle_otp,
    "email.user_invited": handlers.handle_user_invited,
    "email.account_notice": handlers.handle_account_notice,
}

# E-mails to someone who has an account. Not email.otp: a sign-up code goes to
# an address that has none yet.
_ACCOUNT_TOPICS = {"email.user_invited", "email.account_notice"}

# The fields of events that hold a person's ID.
_PERSON_FIELDS = ("user_id", "author_id", "uploaded_by")


async def _forget(payload: dict) -> None:
    """Remove what is kept about a deleted person: the record of each e-mail,
    and the failed events with their address or ID. Safe to repeat.

    A failed user.deleted stays until it expires: it is all that tells whose
    data a service still has to remove."""
    db = get_db()
    person: list[dict] = []
    if user_id := payload.get("user_id"):
        person += [{f"payload.{field}": user_id} for field in _PERSON_FIELDS]
    # An event from before user.deleted carried the address has none.
    if email := payload.get("email"):
        person.append({"payload.email": email})
        # Older records may have the address with other capitals.
        await db.email_logs.delete_many({"to": email}, collation=ANY_CASE)
        # E-mails to the address that Kafka hasn't taken yet. Other queued events
        # name the person by ID only, and still have something to tell.
        await db.event_outbox.delete_many(
            {"topic": {"$ne": "user.deleted"}, "payload.email": email},
            collation=ANY_CASE,
        )
    if person:
        await db.event_dead_letters.delete_many(
            {"topic": {"$ne": "user.deleted"}, "$or": person}, collation=ANY_CASE
        )


async def _account_gone(topic: str, payload: dict) -> bool:
    """Whether the account that this e-mail is for has been deleted. Topics have
    no order between them, so user.deleted can be handled before the e-mail."""
    if topic not in _ACCOUNT_TOPICS:
        return False
    return not await find_by_email(
        get_db().users, payload.get("email") or "", {"deleted_at": None}, {"_id": 1}
    )


async def _process(topic: str, payload: dict) -> None:
    if topic == "user.deleted":
        await _forget(payload)
        return
    handler = _HANDLER_MAP.get(topic)
    if not handler:
        logger.warning("email_no_handler", topic=topic)
        return
    if await _account_gone(topic, payload):
        logger.info("email_not_sent", topic=topic, reason="the account is gone")
        return
    db = get_db()
    result = await db.email_logs.insert_one(
        {
            "topic": topic,
            "type": handlers.email_type(topic, payload),
            "to": payload.get("email"),
            "status": "pending",
            "sent_at": None,
            "error": None,
            "created_at": datetime.now(UTC),
        }
    )
    try:
        await handler(payload)
    except Exception as exc:
        await db.email_logs.update_one(
            {"_id": result.inserted_id},
            {"$set": {"status": "error", "error": str(exc)}},
        )
        raise  # the consumer retries, then keeps it in event_dead_letters
    await db.email_logs.update_one(
        {"_id": result.inserted_id},
        {"$set": {"status": "sent", "sent_at": datetime.now(UTC)}},
    )
    logger.info("email_sent", topic=topic)


events = EventConsumer(
    settings.kafka_bootstrap_servers,
    get_db,
    "notif-svc",
    TOPICS,
    _process,
    username=settings.kafka_username,
    password=settings.kafka_password,
)
start = events.start
stop = events.stop
