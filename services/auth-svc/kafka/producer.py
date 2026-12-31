"""This service's Kafka producer, from the shared package (ADR-0028).

publish() never raises: if Kafka can't take an event, it goes to the
`event_outbox` collection and is sent later (techlearn_common.events, TAD
RISK-14). main.py calls start() and stop(); routers import publish.
"""

from config import settings
from db.mongodb import get_db
from techlearn_common.events import EventProducer

# Topics this service creates with explicit settings, as {topic: {config: value}}.
# Other topics are created by the broker on first use, with its defaults.
ENSURE_TOPICS: dict[str, dict[str, str]] = {
    # Codes expire within 15 minutes; keep them in Kafka no longer than needed
    # (TAD RISK-11).
    "email.otp": {"retention.ms": str(60 * 60 * 1000)},
    # Holds an e-mail address; a day is enough to send it.
    "email.account_notice": {"retention.ms": str(24 * 60 * 60 * 1000)},
    "session.ended": {},
    "user.created": {},
}

events = EventProducer(
    settings.kafka_bootstrap_servers,
    get_db,
    ENSURE_TOPICS,
    username=settings.kafka_username,
    password=settings.kafka_password,
)
start = events.start
stop = events.stop
publish = events.publish
drain_once = events.drain_once
