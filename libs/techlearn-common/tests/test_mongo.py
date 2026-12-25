"""The MongoDB connection (techlearn_common.mongo).

These pin what the copied `db/mongodb.py` files did: the client options, the
database name, `get_db()` before `connect()`, and closing. No server is needed:
PyMongo's client connects in the background, so nothing here reaches one. With
TL_IMPL=service, run from a service's folder, the last test checks that the
service's `db/mongodb.py` configures the package with its settings.
"""

import asyncio
import os
from pathlib import Path
from typing import Any

import pytest
from fastapi import HTTPException

if os.environ.get("TL_IMPL") == "service":
    pytest.importorskip("pymongo")  # a service without the mongo extra skips these

from techlearn_common.mongo import (  # noqa: E402
    CLIENT_OPTIONS,
    MongoConnection,
    either_form,
    object_id,
    reference,
)

URI = "mongodb://127.0.0.1:1/techlearn-tests"


def run(coro):
    return asyncio.run(coro)


def test_get_db_before_connect_fails():
    with pytest.raises(AssertionError, match="call connect"):
        MongoConnection(URI, "techlearn").get_db()


def test_ping_before_connect_fails():
    with pytest.raises(AssertionError, match="call connect"):
        run(MongoConnection(URI, "techlearn").ping())


def test_the_client_options_are_the_services_ones():
    assert CLIENT_OPTIONS == {
        "tz_aware": True,
        "serverSelectionTimeoutMS": 5000,
        "connectTimeoutMS": 5000,
        "socketTimeoutMS": 10000,
        "maxPoolSize": 50,
        "minPoolSize": 5,
        "waitQueueTimeoutMS": 5000,
    }


def test_connect_makes_a_client_with_those_options_and_the_named_database():
    async def go():
        conn = MongoConnection(URI, "techlearn")
        await conn.connect()
        try:
            assert conn.client is not None
            opts = conn.client.options
            assert opts.server_selection_timeout == 5
            assert opts.pool_options.connect_timeout == 5
            assert opts.pool_options.socket_timeout == 10
            assert opts.pool_options.max_pool_size == 50
            assert opts.pool_options.min_pool_size == 5
            assert opts.pool_options.wait_queue_timeout == 5
            db = conn.get_db()
            # The name given, not the one in the URI.
            assert db.name == "techlearn"
            assert db.client is conn.client
        finally:
            await conn.disconnect()

    run(go())


def test_disconnect_closes_the_client_and_is_safe_before_connect():
    class Client:
        closed = False

        async def close(self):
            self.closed = True

    run(MongoConnection(URI, "techlearn").disconnect())  # nothing to close
    conn = MongoConnection(URI, "techlearn")
    client: Any = Client()
    conn.client = client
    run(conn.disconnect())
    assert client.closed


def test_ping_asks_the_admin_database():
    calls = []

    class Admin:
        async def command(self, name):
            calls.append(name)
            return {"ok": 1}

    class Client:
        admin = Admin()

    conn = MongoConnection(URI, "techlearn")
    client: Any = Client()
    conn.client = client
    run(conn.ping())
    assert calls == ["ping"]


def test_ping_raises_when_the_server_does():
    class Admin:
        async def command(self, name):
            raise RuntimeError("no server")

    class Client:
        admin = Admin()

    conn = MongoConnection(URI, "techlearn")
    client: Any = Client()
    conn.client = client
    with pytest.raises(RuntimeError):
        run(conn.ping())


@pytest.mark.skipif(
    os.environ.get("TL_IMPL") != "service", reason="run from a service's folder"
)
def test_the_services_module_configures_the_package():
    if not Path("db/mongodb.py").is_file():
        pytest.skip("this service has no db/mongodb.py")
    from config import settings
    from db import mongodb

    conn = mongodb.mongo
    assert isinstance(conn, MongoConnection)
    assert (conn._uri, conn._db_name) == (settings.mongo_uri, settings.mongo_db_name)
    for name in ("connect", "disconnect", "get_db", "ping"):
        assert getattr(mongodb, name) == getattr(conn, name)


@pytest.mark.parametrize("bad", ["", "not-an-id", "675f9a1c2b3e4d5f6a7b8c9"])
def test_an_id_that_isnt_well_formed_is_not_found(bad):
    with pytest.raises(HTTPException) as refused:
        object_id(bad, "Tutorial not found")
    assert (refused.value.status_code, refused.value.detail) == (
        404,
        "Tutorial not found",
    )


def test_a_well_formed_id_is_read():
    text = "675f9a1c2b3e4d5f6a7b8c9d"
    assert str(object_id(text)) == text


def test_a_reference_is_stored_as_its_targets_id():
    text = "675f9a1c2b3e4d5f6a7b8c9d"
    assert reference(text) == object_id(text)
    assert either_form(text) == {"$in": [text, object_id(text)]}


def test_a_reference_to_nothing_stays_as_it_is():
    assert reference("smoke-user") == "smoke-user"
    assert either_form("smoke-user") == {"$in": ["smoke-user"]}
