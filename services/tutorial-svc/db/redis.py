"""Two Redis clients (ADR-0027).

- get_redis(): the durable instance (noeviction, append-only file) for data
  that must not disappear before it expires: editing locks, WebSocket tickets.
- get_cache(): the cache instance (allkeys-lru) for things that can be lost:
  published-list caches and pub/sub to browsers.
"""

import redis.asyncio as aioredis

from config import settings

pool: aioredis.Redis | None = None
cache: aioredis.Redis | None = None


def get_redis() -> aioredis.Redis:
    return pool


def get_cache() -> aioredis.Redis:
    return cache


async def connect():
    global pool, cache
    pool = aioredis.from_url(settings.redis_url, decode_responses=True)
    cache = aioredis.from_url(
        settings.redis_cache_url or settings.redis_url, decode_responses=True
    )


async def disconnect():
    for client in (pool, cache):
        if client:
            await client.aclose()
