from pymongo import ASCENDING, DESCENDING, TEXT
from pymongo.errors import OperationFailure

from db.mongodb import get_db

DAY = 24 * 60 * 60  # seconds
DEAD_LETTER_TTL = 30 * DAY  # DATA-22
EMAIL_LOG_TTL = 90 * DAY  # D-4
NOTIFICATION_TTL = 365 * DAY  # D-4
HANDLED_EVENT_TTL = 14 * DAY  # Kafka keeps an event 7 days


async def _ensure_ttl(collection, keys: list, seconds: int) -> None:
    """Create a TTL index, replacing an index on the same keys that has none.

    Every uvicorn worker runs this at startup, so each step tolerates the other
    worker having done it first.
    """
    try:
        await collection.create_index(keys, expireAfterSeconds=seconds)
        return
    except OperationFailure as exc:
        if exc.code not in (85, 86):  # IndexOptionsConflict, IndexKeySpecsConflict
            raise
    try:
        await collection.drop_index(keys)
    except OperationFailure as exc:
        if exc.code != 27:  # IndexNotFound: the other worker dropped it
            raise
    try:
        await collection.create_index(keys, expireAfterSeconds=seconds)
    except OperationFailure as exc:
        if exc.code not in (85, 86):
            raise


async def create_indexes() -> None:
    db = get_db()

    # users
    await db.users.create_index([("email", ASCENDING)], unique=True)
    await db.users.create_index([("username", ASCENDING)], unique=True)
    await db.users.create_index([("role", ASCENDING)])

    # sessions (ADR-0030; auth-svc's collection): a person's open sessions, and
    # each record goes when its 30 days are over.
    await db.sessions.create_index([("user_id", ASCENDING), ("ended_at", ASCENDING)])
    await db.sessions.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0)

    # tutorials (created here so they exist before tutorial-svc writes)
    await db.tutorials.create_index([("slug", ASCENDING)], unique=True)
    await db.tutorials.create_index([("status", ASCENDING)])
    await db.tutorials.create_index([("author_id", ASCENDING)])
    await db.tutorials.create_index([("tags", ASCENDING)])
    await db.tutorials.create_index([("category", ASCENDING)])
    # A track's tutorials: renaming or deleting a track updates them (C-2).
    await db.tutorials.create_index([("track_id", ASCENDING)])
    # The home page's counts read only these (tutorial-svc utils/home_counts.py,
    # roadmap P1-25): tracks' counts by ID and category, the stats bar's authors.
    await db.tutorials.create_index([("status", ASCENDING), ("category", ASCENDING)])
    await db.tutorials.create_index(
        [("status", ASCENDING), ("track_id", ASCENDING), ("category", ASCENDING)]
    )
    await db.tutorials.create_index([("status", ASCENDING), ("author_id", ASCENDING)])
    await db.tutorials.create_index(
        [
            ("title", TEXT),
            ("subtitle", TEXT),
            ("description", TEXT),
            ("tags", TEXT),
            ("search_text", TEXT),
        ],
        weights={
            "title": 10,
            "tags": 5,
            "subtitle": 3,
            "description": 2,
            "search_text": 1,
        },
        name="full_text_search",
    )

    # versions
    await db.versions.create_index(
        [("tutorial_id", ASCENDING), ("version_number", DESCENDING)]
    )
    await db.versions.create_index([("tutorial_id", ASCENDING), ("type", ASCENDING)])

    # assets
    await db.assets.create_index([("uploaded_by", ASCENDING)])
    await db.assets.create_index([("asset_type", ASCENDING)])
    await db.assets.create_index([("uploaded_at", DESCENDING)])
    await db.assets.create_index([("transcode_status", ASCENDING)])

    # progress
    await db.progress.create_index(
        [("user_id", ASCENDING), ("tutorial_id", ASCENDING)], unique=True
    )
    await db.progress.create_index([("tutorial_id", ASCENDING)])
    # The stats bar's active learners and reading hours, from recent records only.
    await db.progress.create_index(
        [
            ("last_accessed", ASCENDING),
            ("user_id", ASCENDING),
            ("time_spent_seconds", ASCENDING),
        ]
    )

    # analytics_events
    await db.analytics_events.create_index(
        [("tutorial_id", ASCENDING), ("timestamp", DESCENDING)]
    )
    await db.analytics_events.create_index(
        [("timestamp", ASCENDING)],
        expireAfterSeconds=63_072_000,  # 2 years
    )

    # notifications (tutorial-svc's collection): a person's, newest first, and
    # each one goes after 12 months (D-4).
    await db.notifications.create_index(
        [("user_id", ASCENDING), ("created_at", DESCENDING)]
    )
    await _ensure_ttl(db.notifications, [("created_at", ASCENDING)], NOTIFICATION_TTL)

    # email_logs (notif-svc's collection): found by address when an account is
    # deleted, and each record goes after 90 days (D-4).
    await db.email_logs.create_index([("to", ASCENDING)])
    await _ensure_ttl(db.email_logs, [("created_at", ASCENDING)], EMAIL_LOG_TTL)

    # mqtt_brokers
    await db.mqtt_brokers.create_index([("active", ASCENDING)])

    # invitations (TAD RISK-24): looked up by the hash of the e-mailed token
    await db.users.create_index([("invite_token_hash", ASCENDING)], sparse=True)

    # Kafka fallback outbox and dead letters (TAD RISK-14). Queued e-mail events
    # expire with their codes and links, dead letters after 30 days (DATA-22).
    await db.event_outbox.create_index(
        [("next_attempt_at", ASCENDING), ("created_at", ASCENDING)]
    )
    await db.event_outbox.create_index(
        [("expires_at", ASCENDING)], expireAfterSeconds=0
    )
    # The IDs of handled Kafka events: longer than Kafka keeps the events (A-3).
    await _ensure_ttl(db.handled_events, [("handled_at", ASCENDING)], HANDLED_EVENT_TTL)
    await _ensure_ttl(
        db.event_dead_letters, [("failed_at", DESCENDING)], DEAD_LETTER_TTL
    )
