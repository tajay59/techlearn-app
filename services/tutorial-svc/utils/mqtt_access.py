"""Who may read which live MQTT values through /ws/mqtt (Security model SD-2).

Readers who aren't signed in, and students, get only the broker and topic pairs
that published tutorials use. Authors, editors and admins, who build and review
tutorials, may read any topic; they prove it with a single-use ticket from
POST /api/v1/notifications/ws-ticket.

The published pairs are a Redis set in the cache, built from the published
versions when it is missing and deleted with the other published-list caches
when a tutorial is published, unpublished or deleted
(routers.tutorials.invalidate_published_cache), so it is rebuilt at the next
connection. It also expires after CACHE_TTL seconds.
"""
from __future__ import annotations

PUBLIC_KEY = "mqtt:public_topics"
CACHE_TTL = 600
ANY_TOPIC_ROLES = {"author", "editor", "admin"}

# Redis can't hold an empty set; this member marks a built set with no pairs.
_BUILT = ""
_SEP = "\x1f"  # between broker ID and topic; can't appear in either

# Block type -> how it names its broker and topics (frontend ViewerBlock.vue).
LIVE_BLOCKS = {"mqtt_value", "mqtt_gauge", "mqtt_chart", "sensor_feed"}


def pair(broker_id: str, topic: str) -> str:
    return f"{broker_id}{_SEP}{topic}"


def tree_pairs(layout: list) -> set[str]:
    """Every broker and topic pair the live-data blocks of a page tree read,
    children included."""
    found: set[str] = set()
    for block in layout or []:
        if not isinstance(block, dict):
            continue
        if block.get("type") in LIVE_BLOCKS:
            props = block.get("props") or {}
            broker = props.get("brokerId") or props.get("broker_id")
            topics = [props.get("topic")] + list(props.get("topics") or [])
            for t in topics:
                if isinstance(t, dict):  # a chart's series: {"topic": ..., ...}
                    t = t.get("topic")
                if isinstance(broker, str) and broker and isinstance(t, str) and t:
                    found.add(pair(broker, t))
        found |= tree_pairs(block.get("children") or [])
    return found


async def published_pairs(db) -> set[str]:
    pointers = await db.tutorials.find(
        {"status": "published", "published_version_id": {"$ne": None}},
        {"published_version_id": 1},
    ).to_list(length=None)
    ids = [t["published_version_id"] for t in pointers if t.get("published_version_id")]
    if not ids:
        return set()
    found: set[str] = set()
    async for version in db.versions.find({"_id": {"$in": ids}}, {"page_tree.layout": 1}):
        found |= tree_pairs((version.get("page_tree") or {}).get("layout") or [])
    return found


async def _rebuild(cache, db) -> None:
    pairs = await published_pairs(db)
    pipe = cache.pipeline()
    pipe.delete(PUBLIC_KEY)
    pipe.sadd(PUBLIC_KEY, _BUILT, *pairs)
    pipe.expire(PUBLIC_KEY, CACHE_TTL)
    await pipe.execute()


async def is_public(cache, db, broker_id: str, topic: str) -> bool:
    """Whether a published tutorial reads this pair. Without the cache, the
    answer comes from the database each time."""
    try:
        if not await cache.exists(PUBLIC_KEY):
            await _rebuild(cache, db)
        return bool(await cache.sismember(PUBLIC_KEY, pair(broker_id, topic)))
    except Exception:
        return pair(broker_id, topic) in await published_pairs(db)
