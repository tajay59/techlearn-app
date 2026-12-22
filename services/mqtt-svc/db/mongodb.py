from motor.motor_asyncio import AsyncIOMotorClient

from config import settings

_client: AsyncIOMotorClient = None
_db = None


async def connect():
    global _client, _db
    _client = AsyncIOMotorClient(
        settings.mongo_uri,
        serverSelectionTimeoutMS=5000,
        connectTimeoutMS=5000,
        socketTimeoutMS=10000,
        maxPoolSize=50,
        minPoolSize=5,
        waitQueueTimeoutMS=5000,
    )
    _db = _client[settings.mongo_db_name]


async def disconnect():
    if _client:
        _client.close()


def get_db():
    return _db
