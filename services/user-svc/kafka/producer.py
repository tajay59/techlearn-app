"""This service's Kafka producer, from the shared package (ADR-0028).

publish() never raises: if Kafka can't take an event, it goes to the
`event_outbox` collection and is sent later (techlearn_common.events, TAD
RISK-14). main.py calls start() and stop(); routers import publish.
"""
from techlearn_common.events import EventProducer

from config import settings
from db.mongodb import get_db

# Topics this service creates with explicit settings, as {topic: {config: value}}.
# Other topics are created by the broker on first use, with its defaults.
ENSURE_TOPICS: dict[str, dict[str, str]] = {
    "user.created": {},
    "user.updated": {},
    "user.deleted": {},
    "user.invited": {},
    "session.ended": {},
    # E-mail events carry addresses and invitation links: one day is enough for
    # notif-svc to catch up after an outage (TAD RISK-11).
    "email.user_created": {"retention.ms": str(24 * 60 * 60 * 1000)},
    "email.user_invited": {"retention.ms": str(24 * 60 * 60 * 1000)},
}

events = EventProducer(settings.kafka_bootstrap_servers, get_db, ENSURE_TOPICS)
start = events.start
stop = events.stop
publish = events.publish
drain_once = events.drain_once
