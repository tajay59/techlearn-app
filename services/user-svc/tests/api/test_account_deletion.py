"""Deleting an account (DATA_SCHEMA 13.3), and how long the records about
people are kept (D-4), with a real MongoDB and a fake Kafka."""

from datetime import UTC, datetime, timedelta

import pytest
from bson import ObjectId
from pymongo.errors import AutoReconnect

pytestmark = pytest.mark.asyncio

USERS = "/api/v1/users"
CREATED = datetime(2026, 12, 1, 9, 30, tzinfo=UTC)


async def account(db, name: str = "ann", **fields) -> ObjectId:
    """An account with everything the services store about a person."""
    person = ObjectId()
    await db.users.insert_one(
        {
            "_id": person,
            "username": name,
            "email": f"{name}@example.com",
            "hashed_password": "$argon2id$x",
            "full_name": f"{name.title()} Example",
            "role": "author",
            "is_active": True,
            "created_at": CREATED,
            "updated_at": CREATED,
            "last_login": CREATED,
            "invite_status": "active",
            "editor_prefs": {"collapsed_sections": {}},
            "preferences": {"theme": "dark"},
            "mfa": {"totp_secret_enc": "x", "recovery_codes": []},
            **fields,
        }
    )
    await db.sessions.insert_many(
        [
            {"user_id": str(person), "ended_at": ended, "device": "Firefox"}
            for ended in (None, CREATED)
        ]
    )
    return person


async def assert_erased(db, person: ObjectId) -> None:
    left = await db.users.find_one({"_id": person})
    deleted_at = left.pop("deleted_at")
    assert abs(datetime.now(UTC) - deleted_at) < timedelta(minutes=1)
    assert left == {
        "_id": person,
        "full_name": "Ann Example",
        "created_at": CREATED,
        "is_active": False,
        # Made up, for the previous release and its unique indexes
        "username": f"deleted-{person}",
        "email": f"deleted-{person}@deleted.invalid",
        "role": "viewer",
    }
    assert await db.sessions.count_documents({"user_id": str(person)}) == 0


async def test_a_deletion_erases_the_person_and_keeps_a_name(
    api, db, kafka_events, tokens
):
    """Nothing personal but the name is left, the other services are told whose
    data to remove, and the account can't be reached any more."""
    person, other = await account(db), await account(db, "bob")
    url = f"{USERS}/{person}"
    refused = await api.delete(url, headers=tokens.user("editor").headers)
    assert refused.status_code == 403
    assert (await db.users.find_one({"_id": person}))["is_active"] is True
    assert kafka_events.events == []

    admin = tokens.user("admin")
    r = await api.delete(url, headers=admin.headers)
    assert r.status_code == 204, r.text
    await assert_erased(db, person)
    assert kafka_events.events == [
        ("user.deleted", {"user_id": str(person), "email": "ann@example.com"}),
        (
            "session.ended",
            {"user_id": str(person), "session_id": None, "reason": "account_deleted"},
        ),
    ]
    [entry] = await db.audit_log.find().to_list()
    assert (entry["action"], entry["target_id"], entry["actor_id"]) == (
        "user.delete",
        str(person),
        ObjectId(admin.id),
    )
    assert "Ann" not in str(entry) and "ann@" not in str(entry)

    kafka_events.clear()
    answers = [
        await api.delete(url, headers=admin.headers),
        await api.get(url, headers=admin.headers),
        await api.put(url, json={"is_active": True}, headers=admin.headers),
    ]
    assert [r.status_code for r in answers] == [404, 404, 404]
    assert kafka_events.events == []
    await assert_erased(db, person)
    listed = (await api.get(USERS, headers=admin.headers)).json()
    assert [u["id"] for u in listed["data"]] == [str(other)]
    assert await db.sessions.count_documents({"user_id": str(other)}) == 2


async def test_a_deleted_persons_token_changes_nothing(api, db, tokens):
    """It works for up to 15 minutes after the account is gone."""
    person = await account(db)
    theirs = tokens.user("author", sub=str(person)).headers
    prefs = f"{USERS}/me/editor-prefs"
    assert (await api.get(prefs, headers=theirs)).status_code == 200
    r = await api.delete(f"{USERS}/{person}", headers=tokens.user("admin").headers)
    assert r.status_code == 204
    answers = [
        await api.get(prefs, headers=theirs),
        await api.put(prefs, json={"extra": {"a": 1}}, headers=theirs),
        await api.get(f"{USERS}/{person}", headers=theirs),
    ]
    assert [r.status_code for r in answers] == [404, 404, 404]
    await assert_erased(db, person)


async def test_the_address_and_the_name_can_be_used_again(api, db, tokens):
    person, admin = await account(db), tokens.user("admin")
    url = f"{USERS}/{person}"
    assert (await api.delete(url, headers=admin.headers)).status_code == 204
    r = await api.post(
        f"{USERS}/invite",
        json={"email": "ann@example.com", "full_name": "Ann Again", "role": "student"},
        headers=admin.headers,
    )
    assert r.status_code == 201, r.text
    assert (r.json()["username"], r.json()["id"] == str(person)) == ("ann", False)
    second = await account(db, "bob")  # and a second deletion doesn't clash
    r = await api.delete(f"{USERS}/{second}", headers=admin.headers)
    assert r.status_code == 204


@pytest.mark.parametrize("how", ["asked again", "restarted"])
@pytest.mark.parametrize("failing", ["delete_many", "replace_one"])
async def test_an_interrupted_deletion_is_finished(
    api, db, kafka_events, tokens, monkeypatch, how, failing
):
    """The database fails part way. The account is closed at once, stays in the
    list, and the next request or the next start finishes the work."""
    from pymongo.asynchronous.collection import AsyncCollection

    from kafka.producer import publish
    from utils import erasure

    invited = {"invite_status": "pending", "invite_token_hash": "h"}
    person, admin = await account(db, **invited), tokens.user("admin")
    url = f"{USERS}/{person}"

    async def fails(*_args, **_kwargs):
        raise AutoReconnect("gone")

    with monkeypatch.context() as broken:
        broken.setattr(AsyncCollection, failing, fails)
        with pytest.raises(AutoReconnect):
            await api.delete(url, headers=admin.headers)
    half = await db.users.find_one({"_id": person})
    assert half["is_active"] is False and "invite_token_hash" not in half
    listed = (await api.get(USERS, headers=admin.headers)).json()["data"]
    assert [(u["id"], u["is_active"]) for u in listed] == [(str(person), False)]
    # It can't be brought back.
    r = await api.put(url, json={"is_active": True}, headers=admin.headers)
    assert r.status_code == 404
    r = await api.post(
        f"{USERS}/invite",
        json={"email": "ann@example.com", "full_name": "Ann"},
        headers=admin.headers,
    )
    assert r.status_code == 409

    if how == "asked again":
        other_admin = tokens.user("admin")
        r = await api.delete(url, headers=other_admin.headers)
        assert r.status_code == 204, r.text
    else:
        for _ in range(2):  # every worker does this
            await erasure.finish_interrupted(db, publish)
    await assert_erased(db, person)
    assert set(kafka_events.topics) == {"user.deleted", "session.ended"}
    # Recorded once, for the admin who first asked.
    [entry] = await db.audit_log.find({"action": "user.delete"}).to_list()
    assert entry["actor_id"] == ObjectId(admin.id)


async def test_a_start_goes_on_when_a_deletion_cant_be_finished(db, monkeypatch):
    from structlog.testing import capture_logs

    from utils import erasure

    await account(db, deleted_at=CREATED, deletion={})  # not as this code writes it

    async def publish(*_args):
        raise AssertionError("not reached")

    with capture_logs() as lines:
        await erasure.finish_interrupted(db, publish)
    assert [line["event"] for line in lines] == ["deletion_not_finished"]


@pytest.mark.parametrize(
    ("collection", "field", "days"),
    [
        ("email_logs", "created_at", 90),
        ("notifications", "created_at", 365),
        ("handled_events", "handled_at", 14),
    ],
)
async def test_records_expire(api, db, collection, field, days):
    lifetimes = {
        tuple(index["key"]): index["expireAfterSeconds"]
        async for index in await db[collection].list_indexes()
        if "expireAfterSeconds" in index
    }
    assert lifetimes == {(field,): days * 24 * 60 * 60}


async def test_an_index_that_never_expired_is_replaced(api, db):
    """As on a database where someone added the plain index by hand."""
    from db.indexes import create_indexes

    await db.email_logs.drop_index("created_at_1")
    await db.email_logs.create_index("created_at")
    await create_indexes()
    info = await db.email_logs.index_information()
    assert info["created_at_1"]["expireAfterSeconds"] == 90 * 24 * 60 * 60


@pytest.mark.parametrize("bad", ["not-an-id", "675f9a1c2b3e4d5f6a7b8c9"])
async def test_an_id_that_isnt_well_formed_names_nobody(api, tokens, bad):
    admin = tokens.user("admin").headers
    answers = [
        await api.get(f"{USERS}/{bad}", headers=admin),
        await api.put(f"{USERS}/{bad}", json={"full_name": "Ann"}, headers=admin),
        await api.delete(f"{USERS}/{bad}", headers=admin),
    ]
    assert [r.status_code for r in answers] == [404, 404, 404]
