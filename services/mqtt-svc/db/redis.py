import redis.asyncio as aioredis

from config import settings

_client: aioredis.Redis = None


async def connect():
    global _client
    _client = aioredis.from_url(settings.redis_url, decode_responses=True)


async def disconnect():
    if _client:
        await _client.aclose()


def get_redis():
    return _client
