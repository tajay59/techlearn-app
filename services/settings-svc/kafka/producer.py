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
    "settings.theme_updated": {},
    "settings.banners_updated": {},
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
