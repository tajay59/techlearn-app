"""Indexes for series (Data Schema 5.20) and the audit log (5.18), created at
start-up.

`create_index` does nothing when the index already exists, so this is safe
when every uvicorn worker runs it at once. A failure is logged, not raised:
their pages then load more slowly, but the service still starts.
"""

import structlog
from pymongo import ASCENDING, DESCENDING, TEXT
from pymongo.errors import PyMongoError

log = structlog.get_logger()

AUDIT_LOG_TTL = 2 * 365 * 24 * 60 * 60  # seconds: 2 years (D-4)

INDEXES = [
    ("series", [("slug", ASCENDING)], {"unique": True}),
    ("series", [("status", ASCENDING), ("published_at", DESCENDING)], {}),
    ("series", [("listing.track_id", ASCENDING)], {}),
    ("series", [("listing.tutorial_ids", ASCENDING)], {}),
    ("series", [("author_id", ASCENDING)], {}),
    (
        "series",
        [("listing.title", TEXT), ("listing.summary", TEXT)],
        {"name": "series_text"},
    ),
    (
        "series_versions",
        [("series_id", ASCENDING), ("version_number", ASCENDING)],
        {"unique": True},
    ),
    ("tutorials", [("series_id", ASCENDING)], {}),
    ("audit_log", [("at", ASCENDING)], {"expireAfterSeconds": AUDIT_LOG_TTL}),
    (
        "audit_log",
        [("target_type", ASCENDING), ("target_id", ASCENDING), ("at", DESCENDING)],
        {},
    ),
    ("audit_log", [("action", ASCENDING), ("at", DESCENDING)], {}),
    ("audit_log", [("actor_id", ASCENDING), ("at", DESCENDING)], {}),
]


async def ensure_indexes(db) -> None:
    for collection, keys, options in INDEXES:
        try:
            await db[collection].create_index(keys, **options)
        except PyMongoError:
            log.exception("index_failed", collection=collection, keys=keys)
