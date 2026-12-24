"""A role change, a deactivation and a deletion sign the person out everywhere
(ADR-0030); other changes don't."""

import asyncio
from types import SimpleNamespace

import pytest
from bson import ObjectId
from pymongo import ReturnDocument

import routers.users as users
from models.user import UserUpdate

PERSON, OTHER = ObjectId(), ObjectId()


class Users:
    def __init__(self, doc):
        self.doc = doc

    async def find_one_and_update(self, filter, update, return_document):
        assert return_document == ReturnDocument.BEFORE
        if filter["_id"] != self.doc["_id"]:
            return None
        before = dict(self.doc)
        self.doc.update(update["$set"])
        return before

    async def find_one_and_delete(self, filter, projection):
        if filter["_id"] != self.doc["_id"]:
            return None
        return {k: self.doc[k] for k in ("_id", *projection)}


class AuditLog:
    def __init__(self):
        self.actions = []

    async def insert_one(self, entry):
        self.actions.append(entry["action"])


class Sessions:
    def __init__(self, *user_ids):
        self.docs = [
            {"_id": str(i), "user_id": u, "ended_at": None}
            for i, u in enumerate(user_ids)
        ]

    async def update_many(self, filter, update):
        found = [d for d in self.docs if all(d[k] == v for k, v in filter.items())]
        for doc in found:
            doc.update(update["$set"])
        return SimpleNamespace(modified_count=len(found))

    def reasons(self):
        return [d.get("end_reason") for d in self.docs]


@pytest.fixture
def s(monkeypatch):
    events = []

    async def publish(topic, payload):
        events.append((topic, payload))

    monkeypatch.setattr(users, "publish", publish)
    person = {
        "_id": PERSON,
        "username": "p",
        "email": "p@example.com",
        "full_name": "P",
        "role": "author",
        "is_active": True,
    }
    return SimpleNamespace(
        events=events,
        db=SimpleNamespace(
            users=Users(person),
            sessions=Sessions(str(PERSON), str(PERSON), str(OTHER)),
            audit_log=AuditLog(),
        ),
    )


def update(s, **fields):
    return asyncio.run(
        users.update_user(
            str(PERSON),
            UserUpdate(**fields),
            current_user=("admin-1", "admin"),
            db=s.db,
        )
    )


@pytest.mark.parametrize(
    "fields, reason",
    [
        (dict(role="student"), "role_changed"),
        (dict(is_active=False), "deactivated"),
        (dict(is_active=False, role="student"), "deactivated"),
    ],
)
def test_a_new_role_or_a_deactivation_ends_all_of_the_persons_sessions(
    s, fields, reason
):
    answer = update(s, **fields)
    assert s.db.sessions.reasons() == [reason, reason, None]
    assert s.events[0] == (
        "session.ended",
        {"user_id": str(PERSON), "session_id": None, "reason": reason},
    )
    assert {
        k: answer[k] for k in fields
    } == fields  # the answer shows the account after the change
    assert answer["id"] == str(PERSON)


@pytest.mark.parametrize(
    "fields",
    [dict(full_name="New name"), dict(role="author"), dict(is_active=True), dict()],
)
def test_other_changes_end_nothing(s, fields):
    update(s, **fields)
    assert s.db.sessions.reasons() == [None, None, None]
    assert s.db.audit_log.actions == []
    assert [topic for topic, _ in s.events] == ["user.updated"]


def test_deleting_an_account_ends_its_sessions(s):
    asyncio.run(
        users.delete_user(str(PERSON), current_user=("admin-1", "admin"), db=s.db)
    )
    assert s.db.sessions.reasons() == ["account_deleted", "account_deleted", None]
    assert [topic for topic, _ in s.events] == ["user.deleted", "session.ended"]


def test_the_others_hear_of_a_deletion_even_if_ending_the_sessions_fails(s):
    async def broken(filter, update):
        raise ConnectionError("no database")

    s.db.sessions.update_many = broken
    with pytest.raises(ConnectionError):
        asyncio.run(
            users.delete_user(str(PERSON), current_user=("admin-1", "admin"), db=s.db)
        )
    assert s.events == [
        ("user.deleted", {"user_id": str(PERSON), "email": "p@example.com"})
    ]
