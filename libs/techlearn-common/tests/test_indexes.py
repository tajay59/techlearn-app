"""Creating indexes at start-up (techlearn_common.indexes), when another worker
is doing the same and when MongoDB refuses. The services' own indexes are tested
with a real MongoDB in their API tests."""

import asyncio
import os
from typing import Any

import pytest

if os.environ.get("TL_IMPL") == "service":
    pytest.importorskip("pymongo")  # a service without the mongo extra skips these

from pymongo.errors import AutoReconnect, OperationFailure  # noqa: E402
from structlog.testing import capture_logs  # noqa: E402

from techlearn_common.indexes import EVENT_INDEXES, ensure_indexes  # noqa: E402

CONFLICT, NOT_FOUND = OperationFailure("options", 85), OperationFailure("gone", 27)
TTL = ("logs", [("at", 1)], {"expireAfterSeconds": 60})
PLAIN = ("logs", [("to", 1)], {})
UNIQUE = ("users", [("email", 1)], {"unique": True})


class Collection:
    """Fails each call in turn with what `failures` says, None for success."""

    def __init__(self, *failures):
        self.failures = list(failures)
        self.calls = []

    async def _call(self, name):
        self.calls.append(name)
        failure = self.failures.pop(0) if self.failures else None
        if failure:
            raise failure

    async def create_index(self, keys, **options):
        await self._call("create")

    async def drop_index(self, keys):
        await self._call("drop")


def ensure(index, *failures):
    collection = Collection(*failures)
    db: Any = {index[0]: collection}
    asyncio.run(ensure_indexes(db, [index]))
    return collection.calls


def test_an_index_is_created():
    assert ensure(PLAIN) == ensure(TTL) == ensure(UNIQUE) == ["create"]


@pytest.mark.parametrize(
    "others",
    [
        (None, None),
        (NOT_FOUND, None),  # the other worker dropped the old one
        (None, CONFLICT),  # and created the new one
    ],
)
def test_one_that_never_expired_is_replaced(others):
    assert ensure(TTL, CONFLICT, *others) == ["create", "drop", "create"]


@pytest.mark.parametrize(
    ("index", "failures"),
    [
        (PLAIN, (AutoReconnect("down"),)),
        (PLAIN, (CONFLICT,)),
        (TTL, (OperationFailure("no", 13),)),
        (TTL, (CONFLICT, OperationFailure("no", 13))),
        (TTL, (CONFLICT, None, OperationFailure("no", 13))),
    ],
)
def test_the_service_starts_without_an_index_that_only_saves_time(index, failures):
    with capture_logs() as lines:
        ensure(index, *failures)
    assert [(line["event"], line["collection"]) for line in lines] == [
        ("index_failed", "logs")
    ]


def test_the_service_does_not_start_without_a_unique_index():
    with pytest.raises(OperationFailure):
        ensure(UNIQUE, OperationFailure("duplicates", 11000))


def test_queued_and_failed_events_expire():
    assert {name for name, _, options in EVENT_INDEXES if options} == {
        "event_outbox",
        "handled_events",
        "event_dead_letters",
    }
