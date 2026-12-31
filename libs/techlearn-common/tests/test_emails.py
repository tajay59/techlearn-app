"""E-mail addresses without case (techlearn_common.emails). What MongoDB's
collation and index do is tested with a real one, in user-svc and auth-svc."""

import asyncio
import os
from types import SimpleNamespace

import pytest

if os.environ.get("TL_IMPL") == "service":
    pytest.importorskip("pymongo")  # a service without the mongo extra skips these

from techlearn_common.emails import (  # noqa: E402
    ANY_CASE,
    find_by_email,
    normalise,
)


class Users:
    """`find` as MongoDB answers it: every spelling of the address."""

    def __init__(self, *addresses):
        self.docs = [{"_id": i, "email": a} for i, a in enumerate(addresses)]
        self.asked = None

    def find(self, query, projection=None, collation=None):
        self.asked = (query, projection)
        assert collation is ANY_CASE

        async def to_list(length=None):
            return self.docs

        return SimpleNamespace(to_list=to_list)


def find(users, address, *args):
    found = asyncio.run(find_by_email(users, address, *args))
    return found and found["_id"]


def test_an_address_in_small_letters():
    assert normalise("  Ann@Example.ORG\n") == "ann@example.org"


@pytest.mark.parametrize(
    ("typed", "found"),
    [("Ann@x.org", 1), ("ann@x.org", 2), (" ANN@x.org ", 0), ("anN@x.org", 2)],
)
def test_the_spelling_that_was_typed_comes_first_then_small_letters(typed, found):
    assert find(Users("ANN@x.org", "Ann@x.org", "ann@x.org"), typed) == found


def test_with_neither_the_oldest_account_is_meant():
    assert find(Users("Ann@x.org", "ANN@x.org"), "anN@x.org") == 0


def test_nobody_has_the_address():
    assert find(Users(), "ann@x.org") is None
    # The database takes a full-width a for an a; it is another address.
    assert find(Users("\uff41nn@x.org"), "ann@x.org") is None


def test_the_rest_of_the_question_is_asked_too():
    users = Users("ann@x.org")
    assert find(users, " ann@x.org", {"is_active": True}, {"_id": 1}) == 0
    assert users.asked == (
        {"is_active": True, "email": "ann@x.org"},
        {"_id": 1, "email": 1},
    )
