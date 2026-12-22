"""Indexes for series (Data Schema 5.20), created at start-up.

`create_index` does nothing when the index already exists, so this is safe
when every uvicorn worker runs it at once. A failure is logged, not raised:
series pages then load more slowly, but the service still starts.
"""

import logging

from pymongo import ASCENDING, DESCENDING, TEXT
from pymongo.errors import PyMongoError

log = logging.getLogger(__name__)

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
]


async def ensure_series_indexes(db) -> None:
    for collection, keys, options in INDEXES:
        try:
            await db[collection].create_index(keys, **options)
        except PyMongoError:
            log.exception("series_index_failed collection=%s keys=%s", collection, keys)
