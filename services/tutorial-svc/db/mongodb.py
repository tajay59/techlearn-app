from typing import Optional
from pymongo import AsyncMongoClient
from config import settings

client: Optional[AsyncMongoClient] = None


def get_db():
    assert client is not None, "MongoDB client not initialised — call connect() first"
    return client[settings.mongo_db_name]


async def connect():
    global client
    client = AsyncMongoClient(
        settings.mongo_uri,
        serverSelectionTimeoutMS=5000,
        connectTimeoutMS=5000,
        socketTimeoutMS=10000,
        maxPoolSize=50,
        minPoolSize=5,
        waitQueueTimeoutMS=5000,
    )


async def disconnect():
    if client:
        await client.close()
