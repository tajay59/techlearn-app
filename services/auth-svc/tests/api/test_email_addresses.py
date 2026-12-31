"""Capitals in an e-mail address make no difference (Data Schema C-3), with a
real MongoDB and Redis. Accounts stored before that rule keep the address as it
was typed until the owner has run migration 0007, so each test has both."""

from datetime import UTC, datetime

import pytest
from bson import ObjectId

from utils.passwords import hash_password_sync

pytestmark = pytest.mark.asyncio

AUTH = "/api/v1/auth"
PASSWORD, NEW_PASSWORD = "Correct-horse-1", "Correct-horse-2"
STORED = ["Ann@Example.org", "ann@example.org"]
TYPED = ["Ann@Example.org", "ann@example.org", " ANN@example.ORG "]


async def account(db, email: str, password: str = PASSWORD, **fields) -> ObjectId:
    doc = {
        "username": f"u{ObjectId()}",
        "email": email,
        "hashed_password": hash_password_sync(password),
        "full_name": "Ann Example",
        "role": "viewer",
        "is_active": True,
        "created_at": datetime.now(UTC),
        "last_login": None,
        **fields,
    }
    return (await db.users.insert_one(doc)).inserted_id


async def sign_in(api, email: str, password: str = PASSWORD) -> str | None:
    """The ID of the account it opened, or None when it was refused."""
    r = await api.post(f"{AUTH}/login", data={"username": email, "password": password})
    if r.status_code == 401:
        return None
    assert r.status_code == 200, r.text
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
    return (await api.get(f"{AUTH}/me", headers=headers)).json()["id"]


@pytest.mark.parametrize("stored", STORED)
async def test_any_capitals_sign_in(api, db, stored):
    ann = await account(db, stored)
    for typed in TYPED:
        assert await sign_in(api, typed) == str(ann)
    assert await sign_in(api, "anna@example.org") is None


async def test_of_two_accounts_the_one_spelled_as_typed_is_meant(api, db):
    capital = await account(db, "Ann@example.org")
    small = await account(db, "ann@example.org", NEW_PASSWORD)
    assert await sign_in(api, "Ann@example.org") == str(capital)
    assert await sign_in(api, "ann@example.org", NEW_PASSWORD) == str(small)
    # Spelled like neither: the one that new accounts are spelled like.
    assert await sign_in(api, "ANN@example.org", NEW_PASSWORD) == str(small)


async def test_a_closed_account_does_not_hide_the_open_one(api, db):
    await account(db, "Ann@example.org", is_active=False)
    small = await account(db, "ann@example.org")
    assert await sign_in(api, "Ann@example.org") == str(small)


async def test_a_new_account_is_stored_in_small_letters(api, db, kafka_events):
    body = {"username": "ann", "email": "Ann@Example.org", "password": PASSWORD}
    r = await api.post(f"{AUTH}/register/pre", json={**body, "age_confirmed": True})
    assert r.status_code == 202, r.text
    [code] = kafka_events.payloads("email.otp")
    assert code["email"] == "ann@example.org"
    r = await api.post(
        f"{AUTH}/register/verify", json={"email": "ANN@example.org", "otp": code["otp"]}
    )
    assert r.status_code == 201, r.text
    [user] = await db.users.find().to_list()
    assert user["email"] == "ann@example.org"
    assert user["role"] == "viewer"  # the one role for readers (PRD ACC-9)


@pytest.mark.parametrize("stored", STORED)
async def test_a_taken_address_gets_no_second_account(api, db, kafka_events, stored):
    await account(db, stored)
    for typed in ("aNN@example.org", "ann@example.org"):
        body = {"username": "ann2", "email": typed, "password": PASSWORD}
        r = await api.post(f"{AUTH}/register/pre", json={**body, "age_confirmed": True})
        assert r.status_code == 202
    # One note to the owner, and no code.
    assert kafka_events.topics == ["email.account_notice"]


async def test_an_address_taken_since_the_code_was_sent(api, db, kafka_events):
    body = {"username": "ann2", "email": "ann@example.org", "password": PASSWORD}
    await api.post(f"{AUTH}/register/pre", json={**body, "age_confirmed": True})
    [code] = kafka_events.payloads("email.otp")
    await account(db, "Ann@example.org")
    r = await api.post(
        f"{AUTH}/register/verify", json={"email": body["email"], "otp": code["otp"]}
    )
    assert r.status_code == 409
    assert await db.users.count_documents({}) == 1


@pytest.mark.parametrize("stored", STORED)
async def test_a_forgotten_password(api, db, kafka_events, stored):
    ann = await account(db, stored)
    r = await api.post(f"{AUTH}/forgot-password", json={"email": "ANN@example.org"})
    assert r.status_code == 202
    [code] = kafka_events.payloads("email.otp")
    assert code["email"] == stored
    r = await api.post(
        f"{AUTH}/verify-otp", json={"email": "ann@example.ORG", "otp": code["otp"]}
    )
    assert r.status_code == 200, r.text
    body = {**r.json(), "new_password": NEW_PASSWORD}
    r = await api.post(f"{AUTH}/reset-password", json=body)
    assert r.status_code == 200, r.text
    assert await sign_in(api, stored, NEW_PASSWORD) == str(ann)
    assert await sign_in(api, stored) is None


async def test_open_sessions_are_found_however_the_person_is_stored(api, db):
    """Text now, an ObjectId from a later release on (Data Schema 3.2)."""
    ann = await account(db, "ann@example.org")
    assert await sign_in(api, "ann@example.org")
    await db.sessions.update_many({}, {"$set": {"user_id": ann}})
    r = await api.post(
        f"{AUTH}/login", data={"username": "ann@example.org", "password": PASSWORD}
    )
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
    r = await api.post(f"{AUTH}/logout-all", headers=headers)
    assert r.status_code in (200, 204), r.text
    assert await db.sessions.count_documents({"ended_at": None}) == 0
