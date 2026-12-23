# pyright: strict
"""What every Kafka event carries beside its own fields, and its message key
(docs/api/README.md, decision A-3).

On its own, without aiokafka, because asset-svc's Celery worker builds its
events with it too.
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from techlearn_common.times import rfc3339

SCHEMA_VERSION = 1

# The field that holds the entity's ID, by the first part of the topic's name.
_KEY_FIELDS = {
    "tutorial": "tutorial_id",
    "asset": "asset_id",
    "user": "user_id",
    "session": "user_id",
    "shop": "product_id",
    "email": "email",
}


def with_event_fields(payload: dict[str, Any]) -> dict[str, Any]:
    """The event as it is sent: `event_id`, the same on every resend, so that
    consumers can drop repeats; `occurred_at`; and `schema_version`. An event
    that has them keeps them."""
    return {
        "event_id": str(uuid.uuid4()),
        "occurred_at": rfc3339(datetime.now(UTC)),
        "schema_version": SCHEMA_VERSION,
        **payload,
    }


def event_key(topic: str, payload: dict[str, Any]) -> bytes | None:
    """The message key: the entity's ID, so that a second partition would keep
    each entity's events in order. None for the site's settings, which are not
    about one entity."""
    value = payload.get(_KEY_FIELDS.get(topic.split(".")[0], ""))
    return str(value).encode() if value else None
