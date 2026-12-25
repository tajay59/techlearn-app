# pyright: strict
"""Creating a service's indexes at start-up (Data Schema 3.5).

Each service creates the indexes of the collections it owns. `create_index`
does nothing when the index is there already, so every worker can do this.

The collections of queued and failed events belong to every service, and so do
their indexes: `EVENT_INDEXES`.
"""

from collections.abc import Sequence
from typing import Any

import structlog
from pymongo import ASCENDING, DESCENDING
from pymongo.errors import OperationFailure, PyMongoError

from techlearn_common.mongo import Database

log = structlog.get_logger()

# A collection, its keys, and the index's options.
Index = tuple[str, list[tuple[str, int | str]], dict[str, Any]]

DAY = 24 * 60 * 60  # seconds
_INDEX_NOT_FOUND = 27
_OTHER_OPTIONS = (85, 86)  # IndexOptionsConflict, IndexKeySpecsConflict

# The Kafka fallback (TAD RISK-14). Queued e-mail events expire with their codes
# and links, dead letters after 30 days (DATA-22). The IDs of handled events are
# kept longer than Kafka keeps the events, 7 days (A-3).
EVENT_INDEXES: list[Index] = [
    ("event_outbox", [("next_attempt_at", ASCENDING), ("created_at", ASCENDING)], {}),
    ("event_outbox", [("expires_at", ASCENDING)], {"expireAfterSeconds": 0}),
    ("handled_events", [("handled_at", ASCENDING)], {"expireAfterSeconds": 14 * DAY}),
    (
        "event_dead_letters",
        [("failed_at", DESCENDING)],
        {"expireAfterSeconds": 30 * DAY},
    ),
]


async def _ensure(
    db: Database,
    collection: str,
    keys: list[tuple[str, int | str]],
    options: dict[str, Any],
) -> None:
    """Create the index. One that expires documents replaces an index on the
    same keys that doesn't; another worker may be doing the same."""
    target = db[collection]
    try:
        await target.create_index(keys, **options)
        return
    except OperationFailure as exc:
        if exc.code not in _OTHER_OPTIONS or "expireAfterSeconds" not in options:
            raise
    try:
        await target.drop_index(keys)
    except OperationFailure as exc:
        if exc.code != _INDEX_NOT_FOUND:  # the other worker dropped it
            raise
    try:
        await target.create_index(keys, **options)
    except OperationFailure as exc:
        if exc.code not in _OTHER_OPTIONS:
            raise


async def ensure_indexes(db: Database, indexes: Sequence[Index]) -> None:
    """Create those that are missing.

    A unique index is a rule for the data, so the service doesn't start without
    it. Without any other a page only loads more slowly: that is logged."""
    for collection, keys, options in indexes:
        try:
            await _ensure(db, collection, keys, options)
        except PyMongoError:
            if options.get("unique"):
                raise
            log.exception("index_failed", collection=collection, keys=keys)
