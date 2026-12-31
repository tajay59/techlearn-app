"""Indexes of `users`, which this service owns. The other services create those
of their own collections (Data Schema 3.5)."""

from pymongo import ASCENDING

from db.mongodb import get_db
from techlearn_common.emails import ANY_CASE
from techlearn_common.indexes import EVENT_INDEXES, Index, ensure_indexes

INDEXES: list[Index] = [
    # Unique among the accounts that have one: a deleted account's record needs
    # neither (Data Schema C-4). `$gt: ""` is every string. A `$type` condition
    # says the same, but MongoDB doesn't use such an index to find an address.
    (
        "users",
        [("email", ASCENDING)],
        {
            "name": "email_unique",
            "unique": True,
            "partialFilterExpression": {"email": {"$gt": ""}},
        },
    ),
    (
        "users",
        [("username", ASCENDING)],
        {
            "name": "username_unique",
            "unique": True,
            "partialFilterExpression": {"username": {"$gt": ""}},
        },
    ),
    # Finding an address whatever its capitals (techlearn_common.emails).
    (
        "users",
        [("email", ASCENDING)],
        {"name": "email_any_case", "collation": ANY_CASE},
    ),
    ("users", [("role", ASCENDING)], {}),
    # Invitations (TAD RISK-24): found by the hash of the e-mailed token.
    ("users", [("invite_token_hash", ASCENDING)], {"sparse": True}),
]


async def create_indexes() -> None:
    await ensure_indexes(get_db(), [*INDEXES, *EVENT_INDEXES])
