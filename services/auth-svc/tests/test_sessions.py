"""Sign-in sessions (ADR-0030): rotation, replay, limits, and what ends them.
The routes are called as FastAPI calls them, against in-memory stand-ins."""

import asyncio
import hashlib
from datetime import UTC, datetime, timedelta
from http.cookies import SimpleCookie
from types import SimpleNamespace
from typing import Any

import pytest
from bson import ObjectId
from fakes import Collection, request
from fastapi import HTTPException, Response

import routers.auth as auth
import routers.invite as invite
import routers.password_reset as password_reset
import utils.sessions as sessions
from utils.auth import decode_access_token

READER, OTHER = ObjectId(), ObjectId()
FIREFOX = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:140.0) Gecko/20100101 Firefox/140.0"
)


class Redis:
    def __init__(self, **data):
        self.data = data

    async def get(self, key):
        return self.data.get(key)

    async def delete(self, *keys):
        for key in keys:
            self.data.pop(key, None)


def account(_id, **fields):
    return {
        "_id": _id,
        "email": f"{_id}@example.com",
        "role": "author",
        "is_active": True,
        **fields,
    }


@pytest.fixture
def s(monkeypatch):
    events = []

    async def publish(topic, payload):
        events.append((topic, payload))

    monkeypatch.setattr(sessions, "publish", publish)
    return SimpleNamespace(
        db=SimpleNamespace(
            users=Collection(account(READER), account(OTHER)), sessions=Collection()
        ),
        events=events,
    )


def start(s, user=READER, user_agent=""):
    return asyncio.run(
        sessions.start_session(s.db, str(user), request(user_agent=user_agent))
    )


def refresh(s, token):
    return asyncio.run(arefresh(s, token))


async def arefresh(s, token) -> tuple[int, Any, Any, SimpleCookie]:
    """(status, new refresh token or None, access token claims or None, cookies)."""
    response = Response()
    result = await auth.refresh(request(), response, refresh_token=token, db=s.db)
    if isinstance(result, Response):
        return result.status_code, None, None, cookies(result)
    jar = cookies(response)
    return (
        200,
        jar["refresh_token"].value,
        decode_access_token(result.access_token),
        jar,
    )


def cookies(response):
    jar = SimpleCookie()
    for name, value in response.raw_headers:
        if name == b"set-cookie":
            jar.load(value.decode())
    return jar


def record(s, session_id):
    return next(d for d in s.db.sessions.docs if d["_id"] == session_id)


def backdate(s, session_id, **ages):
    for field, age in ages.items():
        record(s, session_id)[field] = datetime.now(UTC) - age


GRACE_OVER = {"last_used": timedelta(seconds=sessions.GRACE_SECONDS + 1)}


# --- the record -------------------------------------------------------------------


def test_a_sign_in_is_recorded_without_its_secrets(s):
    signed_in = start(s, user_agent=FIREFOX)
    [doc] = s.db.sessions.docs
    _, family, current = signed_in.refresh_token.split(".")
    assert (doc["user_id"], doc["device"], doc["ended_at"]) == (
        str(READER),
        "Firefox on Windows",
        None,
    )
    assert doc["token_hash"] == hashlib.sha256(current.encode()).hexdigest()
    assert (
        family not in str(doc) and current not in str(doc) and FIREFOX not in str(doc)
    )
    assert doc["expires_at"] - doc["created_at"] == timedelta(days=30)


def test_the_access_token_names_the_session_and_lasts_15_minutes(s):
    signed_in = start(s)
    status, _, claims, jar = refresh(s, signed_in.refresh_token)
    assert (
        status == 200
        and claims["sid"] == signed_in.session_id
        and claims["sub"] == str(READER)
    )
    left = claims["exp"] - datetime.now(UTC).timestamp()
    assert 14 * 60 < left <= 15 * 60
    assert jar["refresh_token"]["httponly"] and jar["refresh_token"]["secure"]
    assert jar["refresh_token"]["samesite"] == "strict"


# --- rotation and replay ------------------------------------------------------------


def test_each_refresh_replaces_the_token(s):
    first = start(s).refresh_token
    _, second, _, _ = refresh(s, first)
    _, third, _, _ = refresh(s, second)
    assert len({first, second, third}) == 3
    assert len(s.db.sessions.docs) == 1


def test_replaying_an_old_token_ends_the_session(s):
    signed_in = start(s)
    _, current, _, _ = refresh(s, signed_in.refresh_token)
    backdate(s, signed_in.session_id, **GRACE_OVER)
    status, _, _, jar = refresh(s, signed_in.refresh_token)
    assert status == 401
    assert jar["refresh_token"].value == "" and jar["tl_signed_in"].value == ""
    assert record(s, signed_in.session_id)["end_reason"] == "replayed"
    assert refresh(s, current)[0] == 401  # for whoever holds the newest token too
    assert s.events == [
        (
            "session.ended",
            {
                "user_id": str(READER),
                "session_id": signed_in.session_id,
                "reason": "replayed",
            },
        )
    ]


def test_a_token_from_two_refreshes_ago_is_a_replay_even_within_seconds(s):
    first = start(s)
    _, second, _, _ = refresh(s, first.refresh_token)
    refresh(s, second)
    assert refresh(s, first.refresh_token)[0] == 401
    assert record(s, first.session_id)["end_reason"] == "replayed"


def test_a_token_just_replaced_gets_the_same_replacement(s):
    # A page reloaded before the answer arrived, more than once.
    first = start(s).refresh_token
    replies = [refresh(s, first)[1] for _ in range(3)]
    assert len(set(replies)) == 1 and s.events == []
    assert refresh(s, replies[0])[0] == 200


def test_concurrent_refreshes_change_the_token_once(s, monkeypatch):
    first = start(s)
    updates = []
    real = s.db.sessions.find_one_and_update

    async def counted(*args, **kwargs):
        result = await real(*args, **kwargs)
        updates.append(result is not None)
        return result

    monkeypatch.setattr(s.db.sessions, "find_one_and_update", counted)

    async def both():
        return await asyncio.gather(
            *(arefresh(s, first.refresh_token) for _ in range(5))
        )

    answers = asyncio.run(both())
    assert updates.count(True) == 1 and len(updates) == 5
    assert {a[0] for a in answers} == {200} and len({a[1] for a in answers}) == 1
    assert record(s, first.session_id)["ended_at"] is None


@pytest.mark.parametrize(
    "forge",
    [
        pytest.param(
            lambda sid, fam, cur: f"{sid}.guess.{cur}", id="wrong-family-secret"
        ),
        pytest.param(
            lambda sid, fam, cur: f"{'0' * 32}.{fam}.{cur}", id="unknown-session"
        ),
        pytest.param(lambda sid, fam, cur: sid, id="session-id-alone"),
        pytest.param(
            lambda sid, fam, cur: "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ1In0.c2ln",
            id="a-JWT-from-before",
        ),
    ],
)
def test_a_made_up_token_is_refused_and_cannot_end_the_session(s, forge):
    signed_in = start(s)
    status, _, _, jar = refresh(s, forge(*signed_in.refresh_token.split(".")))
    assert status == 401 and jar["refresh_token"].value == ""
    assert s.events == [] and refresh(s, signed_in.refresh_token)[0] == 200


def test_no_cookie_is_401_and_clears_the_signed_in_flag(s):
    status, _, _, jar = refresh(s, None)
    assert status == 401 and jar["tl_signed_in"].value == ""


# --- limits ---------------------------------------------------------------------------


def test_a_session_ends_30_days_after_the_sign_in_however_often_it_is_used(s):
    signed_in = start(s)
    record(s, signed_in.session_id)["expires_at"] = datetime.now(UTC) + timedelta(
        hours=1
    )
    status, token, _, jar = refresh(s, signed_in.refresh_token)
    assert (
        status == 200 and int(jar["refresh_token"]["max-age"]) <= 3600
    )  # not a new 7 or 30 days
    record(s, signed_in.session_id)["expires_at"] = datetime.now(UTC)
    assert refresh(s, token)[0] == 401


def test_a_refresh_does_not_move_the_absolute_limit(s):
    signed_in = start(s)
    before = record(s, signed_in.session_id)["expires_at"]
    refresh(s, signed_in.refresh_token)
    assert record(s, signed_in.session_id)["expires_at"] == before


def test_an_unused_session_ends_after_7_days(s):
    signed_in = start(s)
    assert signed_in.max_age == 7 * 86400
    backdate(s, signed_in.session_id, last_used=timedelta(days=7, seconds=1))
    assert refresh(s, signed_in.refresh_token)[0] == 401


# --- what ends sessions -----------------------------------------------------------------


def test_sign_out_ends_that_session_only(s):
    here, elsewhere = start(s), start(s)
    response = Response()
    asyncio.run(
        auth.logout(request(), response, refresh_token=here.refresh_token, db=s.db)
    )
    assert cookies(response)["refresh_token"].value == ""
    assert refresh(s, here.refresh_token)[0] == 401
    assert refresh(s, elsewhere.refresh_token)[0] == 200


def test_sign_out_with_a_just_replaced_token_ends_the_session(s):
    signed_in = start(s)
    _, current, _, _ = refresh(s, signed_in.refresh_token)
    asyncio.run(
        auth.logout(
            request(), Response(), refresh_token=signed_in.refresh_token, db=s.db
        )
    )
    assert refresh(s, current)[0] == 401


@pytest.mark.parametrize("token", [None, "", "x", "a.b.c"])
def test_sign_out_without_a_usable_token_still_clears_the_cookies(s, token):
    response = Response()
    asyncio.run(auth.logout(request(), response, refresh_token=token, db=s.db))
    assert cookies(response)["tl_signed_in"].value == ""


def test_sign_out_everywhere_ends_all_of_that_persons_sessions(s):
    mine, others = [start(s), start(s), start(s)], start(s, OTHER)
    asyncio.run(
        auth.logout_all(
            request(), Response(), current_user=(str(READER), "author"), db=s.db
        )
    )
    assert [refresh(s, m.refresh_token)[0] for m in mine] == [401, 401, 401]
    assert refresh(s, others.refresh_token)[0] == 200
    assert s.events == [
        (
            "session.ended",
            {
                "user_id": str(READER),
                "session_id": None,
                "reason": "signed_out_everywhere",
            },
        )
    ]


def reset(s, redis):
    body = password_reset.ResetPasswordRequest(
        reset_token="t", new_password="A-new-password-1"
    )
    return asyncio.run(
        password_reset.reset_password(body, request(), db=s.db, redis=redis)
    )


def test_a_password_reset_ends_all_sessions(s):
    mine, others = [start(s), start(s)], start(s, OTHER)
    reset(s, Redis(**{"pwd_reset_tkn:t": f"{READER}@example.com"}))
    assert [refresh(s, m.refresh_token)[0] for m in mine] == [401, 401]
    assert {
        d["end_reason"] for d in s.db.sessions.docs if d["user_id"] == str(READER)
    } == {"password_reset"}
    assert refresh(s, others.refresh_token)[0] == 200


def test_a_refused_password_reset_ends_nothing(s):
    signed_in = start(s)
    with pytest.raises(HTTPException):
        reset(s, Redis())
    assert refresh(s, signed_in.refresh_token)[0] == 200


def test_a_deactivated_account_cannot_refresh_and_its_sessions_end(s):
    here, elsewhere = start(s), start(s)
    s.db.users.docs[0]["is_active"] = False
    assert refresh(s, here.refresh_token)[0] == 401
    assert record(s, elsewhere.session_id)["end_reason"] == "account_inactive"


def test_the_role_comes_from_the_account(s):
    signed_in = start(s)
    s.db.users.docs[0]["role"] = "student"
    assert refresh(s, signed_in.refresh_token)[2]["role"] == "student"


# --- the other ways to sign in --------------------------------------------------------------


def test_accepting_an_invitation_starts_a_session(s):
    token = "invitation-token-of-20-or-more"
    s.db.users.docs.append(
        account(
            ObjectId(),
            is_active=False,
            invite_status="pending",
            invite_token_hash=hashlib.sha256(token.encode()).hexdigest(),
            invite_expires_at=datetime.now(UTC) + timedelta(days=1),
        )
    )
    response = Response()
    answer = asyncio.run(
        invite.accept_invite(
            invite.InviteAccept(token=token, password="A-new-password-1"),
            request(),
            response,
            db=s.db,
        )
    )
    assert answer.expires_in == 900
    [doc] = s.db.sessions.docs
    assert decode_access_token(answer.access_token)["sid"] == doc["_id"]
    assert refresh(s, cookies(response)["refresh_token"].value)[0] == 200
