"""The MongoDB connection every service opens at start-up (ADR-0024, ADR-0028).

One `AsyncMongoClient` per service process, with the same timeouts and pool
sizes everywhere. A service's `db/mongodb.py` makes one `MongoConnection` from
its settings and exposes `connect`, `disconnect`, `get_db` and `ping`.
"""

from typing import Any

from bson import ObjectId
from fastapi import HTTPException
from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

# What PyMongo reads and writes. The values are Any: MongoDB checks no shape
# yet (Data Schema D-8), and older documents lack newer fields.
Document = dict[str, Any]
Database = AsyncDatabase[Document]

# A request waits at most 5 s for a server or a pooled connection, so a
# database that is down fails health checks and requests quickly instead of
# holding them for PyMongo's 30 s default.
# Times come back in UTC and say so, as they were written: without tz_aware
# they have no offset, and a browser reads such a time as local.
CLIENT_OPTIONS: dict[str, Any] = {
    "tz_aware": True,
    "serverSelectionTimeoutMS": 5000,
    "connectTimeoutMS": 5000,
    "socketTimeoutMS": 10000,
    "maxPoolSize": 50,
    "minPoolSize": 5,
    "waitQueueTimeoutMS": 5000,
}


def object_id(value: str, detail: str | None = None) -> ObjectId:
    """An ID from a request. One that isn't well formed names nothing, so it is
    a 404 like any other unknown ID (docs/api/README.md, section 4.3)."""
    if not ObjectId.is_valid(value):
        raise HTTPException(status_code=404, detail=detail)
    return ObjectId(value)


def reference(value: str) -> ObjectId | str:
    """How a reference to a user or a tutorial is stored: as the ObjectId that
    its target's `_id` is (Data Schema 3.2). An ID that isn't one, from a test
    or an older record, stays as it is and names nothing."""
    return ObjectId(value) if ObjectId.is_valid(value) else value


def either_form(value: str) -> Document:
    """A filter for a reference, whichever way it is stored. Some are still
    text: those that the previous release can only read that way, and those
    written before the migration (Data Schema 3.2)."""
    stored = reference(value)
    return {"$in": [value] if stored == value else [value, stored]}


class MongoConnection:
    """The service's client and database; `connect()` first, at start-up."""

    def __init__(self, uri: str, db_name: str):
        self._uri = uri
        self._db_name = db_name
        self.client: AsyncMongoClient[Document] | None = None

    async def connect(self) -> None:
        # The client connects in the background; this doesn't wait for a server.
        self.client = AsyncMongoClient(self._uri, **CLIENT_OPTIONS)

    async def disconnect(self) -> None:
        if self.client:
            await self.client.close()

    def get_db(self) -> Database:
        assert self.client is not None, (
            "MongoDB client not initialised — call connect() first"
        )
        return self.client[self._db_name]

    async def ping(self) -> None:
        """Raise unless a server answers (for the health endpoint)."""
        assert self.client is not None, (
            "MongoDB client not initialised — call connect() first"
        )
        await self.client.admin.command("ping")
