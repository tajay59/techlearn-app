"""Inviting people through the API (PRD ACC-8), with a real MongoDB and a fake
Kafka (Test Strategy TD-1). Also proves the shared fixtures in a service
without Redis."""

import hashlib

import pytest

pytestmark = pytest.mark.asyncio

INVITE = {"email": "ann@example.com", "full_name": "Ann Example", "role": "author"}


async def invite(api, user, **changes):
    return await api.post(
        "/api/v1/users/invite", json={**INVITE, **changes}, headers=user.headers
    )


async def test_an_invitation_is_stored_as_a_hash_and_mailed_as_a_token(
    api, db, kafka_events, tokens
):
    r = await invite(api, tokens.user("admin"))
    assert r.status_code == 201, r.text
    assert "invite_token_hash" not in r.json()

    (mail,) = kafka_events.payloads("email.user_invited")
    stored = await db.users.find_one({"email": INVITE["email"]})
    assert (
        stored["invite_token_hash"]
        == hashlib.sha256(mail["invite_token"].encode()).hexdigest()
    )
    assert (stored["is_active"], stored["invite_status"]) == (False, "pending")
    assert kafka_events.topics == ["user.invited", "email.user_invited"]


async def test_inviting_again_sends_a_new_link_and_voids_the_old_one(
    api, db, kafka_events, tokens
):
    admin = tokens.user("admin")
    await invite(api, admin)
    old = await db.users.find_one({"email": INVITE["email"]})
    kafka_events.clear()
    assert (await invite(api, admin, role="editor")).status_code == 201
    users = await db.users.find({"email": INVITE["email"]}).to_list(None)
    assert [u["role"] for u in users] == ["editor"]
    assert users[0]["invite_token_hash"] != old["invite_token_hash"]
    assert kafka_events.topics == ["email.user_invited"]


async def test_two_people_with_the_same_mailbox_name_get_different_usernames(
    api, db, tokens
):
    admin = tokens.user("admin")
    first = await invite(api, admin)
    second = await invite(api, admin, email="ann@example.org")
    assert (first.status_code, second.status_code) == (201, 201)
    assert first.json()["username"] != second.json()["username"]


@pytest.mark.parametrize("role", ["student", "viewer", "author", "editor"])
async def test_only_admins_invite(api, db, kafka_events, tokens, role):
    assert (await invite(api, tokens.user(role))).status_code == 403
    assert await db.users.count_documents({}) == 0
    assert kafka_events.events == []


async def test_a_wrong_address_is_refused_in_one_sentence(api, db, tokens):
    r = await invite(api, tokens.user("admin"), email="nobody at example")
    assert r.status_code == 422
    assert r.json()["detail"] == "An email address must have an @-sign."
    assert await db.users.count_documents({}) == 0
