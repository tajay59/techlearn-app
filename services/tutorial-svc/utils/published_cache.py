"""Clearing what readers' lists are cached in, when a published tutorial or a
track changes."""

from redis.asyncio import Redis

from utils import home_counts, mqtt_access


async def invalidate_published_cache(cache: Redis) -> None:
    """Wipe all published-list and category caches, and the home page's track
    counts and stats. Called by publish/unpublish transitions.

    (It used to loop on SCAN until the cursor equalled b"0", but redis-py returns
    an int, so publishing never finished.)"""
    try:
        keys = [
            key
            async for key in cache.scan_iter(match="tutorials:published:*", count=100)
        ]
        keys += [
            home_counts.TRACKS_CACHE_KEY,
            home_counts.PUBLIC_STATS_CACHE_KEY,
        ]
        keys.append(mqtt_access.PUBLIC_KEY)  # the live topics readers may see (SD-2)
        await cache.delete(*keys)
    except Exception:
        pass
    await mqtt_access.topics_changed(cache)  # and the ones mqtt-svc subscribes to
