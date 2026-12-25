"""Indexes of the collections this service owns (Data Schema 3.5 and 5),
created at start-up."""

from pymongo import ASCENDING, DESCENDING, TEXT

from techlearn_common.indexes import DAY, EVENT_INDEXES, Index

AUDIT_LOG_TTL = 2 * 365 * DAY  # D-4
NOTIFICATION_TTL = 365 * DAY  # D-4

INDEXES: list[Index] = [
    ("tutorials", [("slug", ASCENDING)], {"unique": True}),
    ("tutorials", [("author_id", ASCENDING)], {}),
    ("tutorials", [("tags", ASCENDING)], {}),
    # A track's and a series' tutorials: renaming or deleting one updates them.
    ("tutorials", [("track_id", ASCENDING)], {}),
    ("tutorials", [("series_id", ASCENDING)], {}),
    # The published list, the newest first; and one track of it.
    ("tutorials", [("status", ASCENDING), ("published_at", DESCENDING)], {}),
    ("tutorials", [("status", ASCENDING), ("category", ASCENDING)], {}),
    # The home page's counts read only these two (utils/home_counts.py, roadmap
    # P1-25): the tracks' by ID and name, and the stats bar's authors.
    (
        "tutorials",
        [("status", ASCENDING), ("track_id", ASCENDING), ("category", ASCENDING)],
        {},
    ),
    ("tutorials", [("status", ASCENDING), ("author_id", ASCENDING)], {}),
    (  # search-svc's
        "tutorials",
        [
            ("title", TEXT),
            ("subtitle", TEXT),
            ("description", TEXT),
            ("tags", TEXT),
            ("search_text", TEXT),
        ],
        {
            "weights": {
                "title": 10,
                "tags": 5,
                "subtitle": 3,
                "description": 2,
                "search_text": 1,
            },
            "name": "full_text_search",
        },
    ),
    ("versions", [("tutorial_id", ASCENDING), ("version_number", DESCENDING)], {}),
    ("tracks", [("slug", ASCENDING)], {"unique": True}),
    (
        "progress",
        [("user_id", ASCENDING), ("tutorial_id", ASCENDING)],
        {"unique": True},
    ),
    ("progress", [("tutorial_id", ASCENDING)], {}),
    (  # a reader's first vote is final (D-7); also counts a poll's votes
        "poll_votes",
        [("tutorial_id", ASCENDING), ("block_id", ASCENDING), ("user_id", ASCENDING)],
        {"unique": True},
    ),
    ("poll_votes", [("user_id", ASCENDING)], {}),
    # The stats bar's active learners and reading hours, from recent records only.
    (
        "progress",
        [
            ("last_accessed", ASCENDING),
            ("user_id", ASCENDING),
            ("time_spent_seconds", ASCENDING),
        ],
        {},
    ),
    ("notifications", [("user_id", ASCENDING), ("created_at", DESCENDING)], {}),
    (
        "notifications",
        [("created_at", ASCENDING)],
        {"expireAfterSeconds": NOTIFICATION_TTL},
    ),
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
    ("audit_log", [("at", ASCENDING)], {"expireAfterSeconds": AUDIT_LOG_TTL}),
    (
        "audit_log",
        [("target_type", ASCENDING), ("target_id", ASCENDING), ("at", DESCENDING)],
        {},
    ),
    ("audit_log", [("action", ASCENDING), ("at", DESCENDING)], {}),
    ("audit_log", [("actor_id", ASCENDING), ("at", DESCENDING)], {}),
    *EVENT_INDEXES,
]
