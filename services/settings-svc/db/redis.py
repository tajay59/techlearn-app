import redis.asyncio as aioredis

from config import settings

pool: aioredis.Redis = None


def get_redis() -> aioredis.Redis:
    return pool


async def connect():
    global pool
    pool = aioredis.from_url(settings.redis_url, decode_responses=True)


async def disconnect():
    if pool:
        await pool.aclose()
