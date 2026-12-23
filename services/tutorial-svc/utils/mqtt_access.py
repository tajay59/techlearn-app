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

Which blocks read which pairs is in techlearn_common.live_topics, shared with
mqtt-svc, which subscribes only to the pairs in use.
"""

from __future__ import annotations

import time

from redis.asyncio import Redis

from techlearn_common import live_topics
from techlearn_common.live_topics import LIVE_BLOCKS, pair, tree_pairs  # noqa: F401  (used by tests and callers)

PUBLIC_KEY = "mqtt:public_topics"
CACHE_TTL = 600
ANY_TOPIC_ROLES = {"author", "editor", "admin"}

# Redis can't hold an empty set; this member marks a built set with no pairs.
_BUILT = ""


async def topics_changed(cache: Redis) -> None:
    """Tell mqtt-svc that the pairs in use may have changed, so it subscribes
    to new ones and drops old ones within seconds (SD-2). Never raises: mqtt-svc
    also rebuilds its list every few minutes."""
    try:
        await cache.incr(live_topics.REV_KEY)
    except Exception:
        pass


async def record_request(cache, broker_id: str, topic: str) -> None:
    """An author, editor or admin opened a pair, as the builder does for a
    block not saved yet. mqtt-svc subscribes to it for
    live_topics.REQUESTED_TTL seconds. Never raises."""
    if not live_topics.subscribable(topic):
        return
    try:
        # zadd answers 1 for a pair it didn't hold: only then is it news to mqtt-svc.
        if await cache.zadd(
            live_topics.REQUESTED_KEY, {pair(broker_id, topic): int(time.time())}
        ):
            await cache.incr(live_topics.REV_KEY)
    except Exception:
        pass


async def published_pairs(db) -> set[str]:
    pointers = await db.tutorials.find(
        {"status": "published", "published_version_id": {"$ne": None}},
        {"published_version_id": 1},
    ).to_list(length=None)
    ids = [t["published_version_id"] for t in pointers if t.get("published_version_id")]
    if not ids:
        return set()
    found: set[str] = set()
    async for version in db.versions.find(
        {"_id": {"$in": ids}}, {"page_tree.layout": 1}
    ):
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
