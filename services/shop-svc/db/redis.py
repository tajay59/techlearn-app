import redis.asyncio as aioredis

from config import settings

pool: aioredis.Redis = None


def get_redis() -> aioredis.Redis:
    return pool


async def connect():
    global pool
    # A cache that stalls must not hold up the request that uses it: after 2 s
    # the call fails, and callers treat that as a miss or skip the clearing.
    pool = aioredis.from_url(
        settings.redis_url,
        decode_responses=True,
        socket_timeout=2,
        socket_connect_timeout=2,
    )


async def disconnect():
    if pool:
        await pool.aclose()
