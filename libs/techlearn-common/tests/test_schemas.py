"""The collections' schemas (techlearn_common.schemas, DATA_SCHEMA D-8): who
gets which, and that a service starts whatever MongoDB answers. With a real
MongoDB: services/tutorial-svc/tests/api/test_schemas.py."""

import asyncio
import os
import re
from pathlib import Path
from typing import Any

import pytest

if os.environ.get("TL_IMPL") == "service":
    pytest.importorskip("pymongo")  # a service without the mongo extra skips these

from pymongo.errors import (  # noqa: E402
    AutoReconnect,
    CollectionInvalid,
    OperationFailure,
)
from structlog.testing import capture_logs  # noqa: E402

from techlearn_common import schemas  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
PRIVATE = {
    "users",
    "sessions",
    "mqtt_brokers",
    "email_logs",
    "event_outbox",
    "event_dead_letters",
}


class Database:
    """The collections it has, and what `create` and `collMod` answer."""

    def __init__(self, present=(), create=None, modify=None, listing=None):
        self.present = present
        self.failures: dict[str, Any] = {
            "create": create,
            "collMod": modify,
            "list": listing,
        }
        self.calls = []

    def _call(self, command, name):
        self.calls.append((command, name))
        if self.failures[command]:
            raise self.failures[command]

    async def list_collections(self, filter):
        if self.failures["list"]:
            raise self.failures["list"]

        async def each():
            for collection in self.present:
                yield collection

        return each()

    async def create_collection(self, name, **options):
        self._call("create", name)

    async def command(self, command, name, **options):
        self._call(command, name)


def apply(service="shop-svc", **answers):
    db: Any = Database(**answers)
    with capture_logs() as logs:
        asyncio.run(schemas.apply_schemas(db, service))
    return db.calls, [entry["event"] for entry in logs]


PRESENT = {"name": "shop_products", "options": schemas.validation("shop_products")}
OLDER = {"name": "shop_products"}
CREATE, MODIFY = ("create", "shop_products"), ("collMod", "shop_products")


def test_a_collection_gets_its_schema_once():
    assert apply() == ([CREATE], [])
    assert apply(present=[OLDER]) == ([MODIFY], ["schema_applied"])
    assert apply(present=[PRESENT]) == ([], [])


@pytest.mark.parametrize(
    "faster", [CollectionInvalid("exists"), OperationFailure("exists", 48)]
)
def test_another_worker_may_create_the_collection_first(faster):
    assert apply(create=faster) == ([CREATE, MODIFY], ["schema_applied"])


def test_a_service_starts_without_its_schemas():
    denied, broken = OperationFailure("no", 13), OperationFailure("bad", 9)
    assert apply(present=[OLDER], modify=denied)[1] == ["schemas_not_allowed"]
    assert apply(present=[OLDER], modify=broken)[1] == ["schemas_failed"]
    assert apply(create=broken) == ([CREATE], ["schemas_failed"])
    assert apply(listing=AutoReconnect("gone")) == ([], ["schemas_failed"])


def test_mongodb_never_warns_about_a_private_collection():
    """Its log would then hold the document (DATA_SCHEMA 3.5)."""
    assert {n for n, c in schemas.COLLECTIONS.items() if c.private} == PRIVATE
    for service in ("auth-svc", "user-svc", "mqtt-svc", "notif-svc"):
        assert apply(service) == ([], [])


def test_every_service_may_set_the_schemas_of_its_own_collections():
    script = (ROOT / "mongo/init/10-service-users.js").read_text(encoding="utf-8")
    lists = script.split("const services = {")[1].split("\n};")[0]
    allowed = {
        f"{service}-svc": set(re.findall(r'"(\w+)"', names))
        for service, names in re.findall(r"(\w+): \[(.*?)\]", lists, re.DOTALL)
    }
    owned: dict[str, set[str]] = {service: set() for service in allowed}
    for name, collection in schemas.COLLECTIONS.items():
        if collection.owner:
            owned[collection.owner].add(name)
    assert allowed == owned


def test_a_required_field_is_a_known_one():
    for name, collection in schemas.COLLECTIONS.items():
        required = f"{collection.required} {collection.or_required}".split()
        assert set(required) <= set(collection.fields), name
