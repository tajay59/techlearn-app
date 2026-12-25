"""The second factor (TRD SEC-9, PRD ACC-10, ADR-0031): who must have one, the
two steps of a sign-in, what a code and a challenge are worth, recovery codes,
settings, resets, and that a password reset doesn't go around it (TC-ACC-24 to
TC-ACC-34). The routes are called as FastAPI calls them, against in-memory
stand-ins and a clock the tests move; a phone is `App`."""

import asyncio
import base64
import copy
import hashlib
import logging
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any

import bcrypt
import pytest
import structlog
from bson import ObjectId
from cryptography.fernet import Fernet
from fakes import Clock, Collection, Redis, request
from fastapi import BackgroundTasks, HTTPException, Response
from test_sessions import cookies

import reset_second_factor as command
import routers.auth as auth
import routers.invite as invite
import routers.password_reset as password_reset
import routers.second_factor as routes
import utils.account_notices as notices
import utils.sessions as sessions
from models.auth import CodeRequest, PasswordAndCode, ResetRequest, SetupRequest
from techlearn_common.auth import account_role
from utils import challenges, passwords, second_factor
from utils.auth import decode_access_token

PASSWORD = "Correct-horse-1"
HASH = bcrypt.hashpw(
    PASSWORD.encode(), bcrypt.gensalt(rounds=4)
).decode()  # cheap; argon2 needs 64 MiB
ROLES = {
    "admin": True,
    "editor": True,
    "author": False,
    "viewer": False,
    "student": False,
}


class App:
    """An authenticator app: only the secret and the clock, as on a phone."""

    def __init__(self, secret, clock, drift=0):
        self.secret, self.clock, self.drift = secret, clock, drift

    def code(self):
        return second_factor.code_at(
            self.secret, int(self.clock.now + self.drift) // 30
        )


@pytest.fixture(autouse=True)
def quick_hashes(monkeypatch):
    """Recovery codes hashed with little memory; the settings are read back
    from the stored hash, as in production."""
    from argon2.profiles import CHEAPEST

    monkeypatch.setattr(second_factor, "PROFILE", CHEAPEST)
    monkeypatch.setattr(second_factor._hash_recovery, "__defaults__", (CHEAPEST,))
    # A semaphore belongs to the loop it was first waited on; each test has its own.
    monkeypatch.setattr(passwords, "_SLOTS", asyncio.Semaphore(2))


@pytest.fixture
def s(monkeypatch):
    clock, sent, logged = Clock(), [], []

    async def publish(topic, payload):
        sent.append((topic, payload))

    monkeypatch.setattr(sessions, "publish", publish)
    monkeypatch.setattr(notices, "publish", publish)
    monkeypatch.setattr(second_factor, "time", clock)
    structlog.configure(
        processors=[lambda _l, _m, event: logged.append(dict(event)) or ""],
        wrapper_class=structlog.make_filtering_bound_logger(logging.NOTSET),
        cache_logger_on_first_use=False,
    )
    yield SimpleNamespace(
        clock=clock,
        redis=Redis(clock),
        sent=sent,
        logged=logged,
        db=SimpleNamespace(
            users=Collection(), sessions=Collection(), audit_log=Collection()
        ),
    )
    structlog.reset_defaults()


def add(s, role, app=False, **fields) -> tuple[ObjectId, Any, list[str]]:
    """An account, by default without a second factor. Returns (its ID, its app, its recovery codes)."""
    user_id = ObjectId()
    doc = {
        "_id": user_id,
        "email": f"{role}-{user_id}@example.com",
        "full_name": role.title(),
        "role": role,
        "is_active": True,
        "hashed_password": HASH,
        **fields,
    }
    codes, phone = [], None
    if app:
        secret = second_factor.new_secret()
        codes, stored = second_factor._new_recovery_codes()
        doc["mfa"] = {
            "totp_secret_enc": second_factor.encrypt(secret),
            "enrolled_at": datetime.now(UTC),
            "last_step": 0,
            "recovery_codes": stored,
        }
        phone = App(secret, s.clock)
    s.db.users.docs.append(doc)
    return user_id, phone, codes


def account(s, user_id):
    return next(d for d in s.db.users.docs if d["_id"] == user_id)


async def acall(route, *args, **kwargs) -> tuple[int, Any]:
    """(status, answer or detail)"""
    try:
        answer = await route(*args, **kwargs)
    except HTTPException as exc:
        return exc.status_code, exc.detail
    return (answer.status_code, None) if isinstance(answer, Response) else (200, answer)


def call(route, *args, **kwargs) -> tuple[int, Any]:
    return asyncio.run(acall(route, *args, **kwargs))


def password_step(s, user_id, password=PASSWORD, ip="203.0.113.7"):
    s.redis.data.pop(
        f"login_rl:{ip}", None
    )  # the 5-a-minute limit isn't what is tested here
    response = Response()
    status, answer = call(
        auth.login,
        request(ip),
        response,
        BackgroundTasks(),
        SimpleNamespace(username=account(s, user_id)["email"], password=password),
        db=s.db,
        redis=s.redis,
    )
    return status, answer, cookies(response)


def challenge(s, user_id, **kwargs):
    status, answer, _ = password_step(s, user_id, **kwargs)
    assert status == 200
    return answer.challenge


def code_step(s, token, code, ip="203.0.113.7", route=routes.login_with_code):
    response = Response()
    status, answer = call(
        route,
        CodeRequest(challenge=token, code=code),
        request(ip),
        response,
        db=s.db,
        redis=s.redis,
    )
    return status, answer, cookies(response)


def wrong(app):
    """Six digits that are none of the codes accepted now."""
    now = int(app.clock.now) // 30
    good = {second_factor.code_at(app.secret, now + d) for d in (-1, 0, 1)}
    return next(c for c in (f"{n:06d}" for n in range(10)) if c not in good)


def signed_in(s, user_id, app=None):
    """(claims, refresh token) of a complete sign-in."""
    status, answer, jar = password_step(s, user_id)
    if app:
        status, answer, jar = code_step(s, answer.challenge, app.code())
        s.clock.now += 60  # the next code
    assert status == 200
    return decode_access_token(answer.access_token), jar["refresh_token"].value


def refresh(s, token):
    return call(auth.refresh, request(), Response(), refresh_token=token, db=s.db)[0]


def notes(s):
    return [p["kind"] for t, p in s.sent if t == "email.account_notice"]


# --- codes (RFC 6238) ----------------------------------------------------------------


@pytest.mark.parametrize(
    "at,code",
    [  # RFC 6238 appendix B, SHA-1; the last 6 of its 8 digits
        (59, "287082"),
        (1111111109, "081804"),
        (1111111111, "050471"),
        (1234567890, "005924"),
        (2000000000, "279037"),
    ],
)
# TC-ACC-27
def test_codes_match_the_rfc(at, code):
    assert second_factor.code_at(b"12345678901234567890", at // 30) == code


# TC-ACC-27
@pytest.mark.parametrize(
    "drift,ok", [(-30, True), (0, True), (30, True), (-60, False), (60, False)]
)
def test_a_phone_clock_may_be_half_a_minute_off(s, drift, ok):
    user_id, app, _ = add(s, "admin", app=True)
    app.drift = drift
    assert (code_step(s, challenge(s, user_id), app.code())[0] == 200) is ok


# TC-ACC-24
def test_the_app_gets_the_same_secret_as_text_and_in_the_qr_code(s):
    user_id, _, _ = add(s, "admin")
    _, step, _ = password_step(s, user_id)
    assert step.otpauth_uri.startswith("otpauth://totp/TechLearn:")
    assert (
        f"secret={step.secret}" in step.otpauth_uri
        and "issuer=TechLearn" in step.otpauth_uri
    )
    assert len(base64.b32decode(step.secret)) == 20


# --- who must have one -----------------------------------------------------------------


# TC-ACC-30
@pytest.mark.parametrize("role,required", ROLES.items())
def test_a_role_that_must_have_one_gets_no_session_from_the_password(s, role, required):
    user_id, _, _ = add(s, role)
    status, answer, jar = password_step(s, user_id)
    assert status == 200
    if required:
        assert answer.second_step == "setup" and not hasattr(answer, "access_token")
        assert not jar and s.db.sessions.docs == []
    else:
        assert (
            answer.access_token
            and jar["refresh_token"].value
            and len(s.db.sessions.docs) == 1
        )


# TC-ACC-25
@pytest.mark.parametrize("role", ROLES)
def test_whoever_has_one_gets_no_session_from_the_password(s, role):
    user_id, app, _ = add(s, role, app=True)
    status, answer, jar = password_step(s, user_id)
    assert (status, answer.second_step, answer.secret) == (200, "code", None)
    assert not jar and s.db.sessions.docs == []
    status, answer, jar = code_step(s, answer.challenge, app.code())
    assert status == 200 and jar["refresh_token"].value
    assert decode_access_token(answer.access_token)["role"] == account_role(role)
    assert s.db.sessions.docs[0]["second_factor"] is True


# TC-ACC-30
def test_a_session_without_one_ends_at_the_next_refresh_after_a_promotion(s):
    # user-svc ends the sessions at a role change; this holds even if that failed,
    # and for sessions from before the rule.
    user_id, _, _ = add(s, "author")
    _, token = signed_in(s, user_id)
    assert refresh(s, token) == 200
    _, token = signed_in(s, user_id)
    account(s, user_id)["role"] = "editor"
    assert refresh(s, token) == 401
    assert s.db.sessions.docs[1]["end_reason"] == "second_factor_required"
    del s.db.sessions.docs[0]["second_factor"]  # an old record
    s.db.sessions.docs[0]["ended_at"] = None
    assert password_step(s, user_id)[1].second_step == "setup"


# TC-ACC-25
def test_a_session_with_one_goes_on_refreshing(s):
    user_id, app, _ = add(s, "admin", app=True)
    _, token = signed_in(s, user_id, app)
    assert refresh(s, token) == 200


# TC-ACC-30
def test_finishing_a_sign_in_without_the_second_step_is_refused_in_code(s):
    from utils.sign_in import finish_sign_in

    user_id, _, _ = add(s, "admin")
    with pytest.raises(RuntimeError):
        asyncio.run(
            finish_sign_in(
                s.db, account(s, user_id), request(), Response(), with_code=False
            )
        )


# --- setting it up at the first sign-in ---------------------------------------------------


# TC-ACC-24
def test_setting_up_at_sign_in(s):
    user_id, _, _ = add(s, "admin")
    _, step, _ = password_step(s, user_id)
    app = App(base64.b32decode(step.secret), s.clock)
    assert "mfa" not in account(s, user_id)  # nothing counts before a code
    status, answer, jar = code_step(
        s, step.challenge, app.code(), route=routes.login_with_setup
    )
    assert (
        status == 200
        and jar["refresh_token"].value
        and len(set(answer.recovery_codes)) == 10
    )
    mfa = account(s, user_id)["mfa"]
    assert step.secret not in str(mfa) and not any(
        c.replace("-", "") in str(mfa) for c in answer.recovery_codes
    )
    assert notes(s) == ["second_factor_on"]
    # The code that confirmed it doesn't work a second time.
    assert code_step(s, challenge(s, user_id), app.code())[0] == 400
    s.clock.now += 30
    assert code_step(s, challenge(s, user_id), app.code())[0] == 200


# TC-ACC-24
def test_an_old_bcrypt_password_survives_both_steps(s):
    # The first sign-in after the deploy: the hash is renewed on the way.
    user_id, _, _ = add(s, "editor")
    assert account(s, user_id)["hashed_password"].startswith("$2b$")
    _, step, _ = password_step(s, user_id)
    assert account(s, user_id)["hashed_password"].startswith("$argon2id$")
    app = App(base64.b32decode(step.secret), s.clock)
    assert (
        code_step(s, step.challenge, app.code(), route=routes.login_with_setup)[0]
        == 200
    )


# TC-ACC-24
def test_wrong_setup_codes_end_the_setup_without_locking_the_account(s):
    user_id, _, _ = add(s, "admin")
    _, step, _ = password_step(s, user_id)
    app = App(base64.b32decode(step.secret), s.clock)
    results = [
        code_step(s, step.challenge, wrong(app), route=routes.login_with_setup)[0]
        for _ in range(10)
    ]
    assert results == [400] * 9 + [401]
    assert (
        code_step(s, step.challenge, app.code(), route=routes.login_with_setup)[0]
        == 401
    )
    assert "mfa" not in account(s, user_id) and password_step(s, user_id)[0] == 200


# TC-ACC-24
def test_two_setups_at_once_leave_one_app(s):
    user_id, _, _ = add(s, "admin")
    steps = [password_step(s, user_id)[1] for _ in range(2)]
    apps = [App(base64.b32decode(step.secret), s.clock) for step in steps]
    results = [
        code_step(s, step.challenge, app.code(), route=routes.login_with_setup)[0]
        for step, app in zip(steps, apps, strict=True)
    ]
    assert results == [200, 401]
    assert (
        second_factor.decrypt(account(s, user_id)["mfa"]["totp_secret_enc"])
        == apps[0].secret
    )


# TC-ACC-24
def test_an_invited_editor_sets_it_up_before_the_first_session(s):
    token = "invitation-token-of-20-or-more"
    pending = {
        "is_active": False,
        "invite_status": "pending",
        "hashed_password": "",
        "invite_token_hash": hashlib.sha256(token.encode()).hexdigest(),
        "invite_expires_at": datetime.now(UTC) + timedelta(days=1),
    }
    user_id, _, _ = add(s, "editor", **pending)
    response = Response()
    _, step = call(
        invite.accept_invite,
        invite.InviteAccept(token=token, password=PASSWORD),
        request(),
        response,
        db=s.db,
        redis=s.redis,
    )
    assert (
        step.second_step == "setup"
        and not cookies(response)
        and s.db.sessions.docs == []
    )
    app = App(base64.b32decode(step.secret), s.clock)
    assert (
        code_step(s, step.challenge, app.code(), route=routes.login_with_setup)[0]
        == 200
    )


# --- a challenge -------------------------------------------------------------------------


# TC-ACC-26
def test_a_challenge_works_once(s):
    user_id, app, codes = add(s, "admin", app=True)
    token = challenge(s, user_id)
    assert code_step(s, token, app.code())[0] == 200
    s.clock.now += 30
    assert code_step(s, token, app.code())[0] == 401
    assert code_step(s, token, codes[0])[0] == 401
    assert len(s.db.sessions.docs) == 1


# TC-ACC-26
def test_a_challenge_expires(s):
    user_id, app, _ = add(s, "admin", app=True)
    token = challenge(s, user_id)
    s.clock.now += challenges.lifetime("code") - 1
    assert code_step(s, token, wrong(app))[0] == 400
    s.clock.now += 1
    assert code_step(s, token, app.code())[0] == 401
    assert s.db.sessions.docs == []


# TC-ACC-28
def test_a_challenge_ends_after_five_wrong_codes(s):
    user_id, app, codes = add(s, "admin", app=True)
    token = challenge(s, user_id)
    assert [code_step(s, token, wrong(app))[0] for _ in range(5)] == [400] * 4 + [401]
    assert (
        code_step(s, token, app.code())[0] == 401
        and code_step(s, token, codes[0])[0] == 401
    )


# TC-ACC-26
def test_a_challenge_is_no_token_and_isnt_stored_readably(s):
    user_id, _, _ = add(s, "admin", app=True)
    token = challenge(s, user_id)
    with pytest.raises(HTTPException):
        decode_access_token(token)
    assert refresh(s, token) == 401
    assert token not in str(s.redis.data)


# TC-ACC-26
@pytest.mark.parametrize("made_up", ["x" * 43, "0" * 64])
def test_a_made_up_challenge_is_refused(s, made_up):
    _, app, _ = add(s, "admin", app=True)
    assert code_step(s, made_up, app.code())[0] == 401


# TC-ACC-26
def test_a_challenge_works_only_for_its_own_step(s):
    new, _, _ = add(s, "admin")
    old, app, _ = add(s, "editor", app=True)
    assert code_step(s, challenge(s, new), "123456")[0] == 401
    assert (
        code_step(s, challenge(s, old), app.code(), route=routes.login_with_setup)[0]
        == 401
    )


# TC-ACC-26
@pytest.mark.parametrize(
    "change", [{"is_active": False}, {"hashed_password": "$2b$04$other"}, {"mfa": None}]
)
def test_a_challenge_ends_when_the_account_changes(s, change):
    user_id, app, _ = add(s, "admin", app=True)
    token = challenge(s, user_id)
    account(s, user_id).update(change)
    assert code_step(s, token, app.code())[0] == 401


# --- a code works once ----------------------------------------------------------------------


# TC-ACC-27
def test_a_code_cannot_be_used_twice(s):
    user_id, app, _ = add(s, "admin", app=True)
    code = app.code()
    assert code_step(s, challenge(s, user_id), code)[0] == 200
    assert code_step(s, challenge(s, user_id), code)[0] == 400
    s.clock.now += 30  # still inside the clock tolerance
    assert code_step(s, challenge(s, user_id), code)[0] == 400
    assert code_step(s, challenge(s, user_id), app.code())[0] == 200


# TC-ACC-27
def test_an_older_code_is_refused_after_a_newer_one(s):
    user_id, app, _ = add(s, "admin", app=True)
    older = app.code()
    s.clock.now += 30
    assert code_step(s, challenge(s, user_id), app.code())[0] == 200
    assert code_step(s, challenge(s, user_id), older)[0] == 400


# TC-ACC-27
@pytest.mark.parametrize("same_challenge", [True, False])
def test_the_same_code_sent_at_once_starts_one_session(s, same_challenge):
    user_id, app, _ = add(s, "admin", app=True)
    tokens = (
        [challenge(s, user_id)] * 4
        if same_challenge
        else [challenge(s, user_id) for _ in range(4)]
    )

    async def together():
        return await asyncio.gather(
            *(
                acall(
                    routes.login_with_code,
                    CodeRequest(challenge=t, code=app.code()),
                    request(),
                    Response(),
                    db=s.db,
                    redis=s.redis,
                )
                for t in tokens
            )
        )

    assert sorted(status for status, _ in asyncio.run(together())).count(200) == 1
    assert len(s.db.sessions.docs) == 1


# --- guessing -------------------------------------------------------------------------------


# TC-ACC-28
def test_wrong_codes_lock_like_wrong_passwords_and_the_password_does_not_clear_them(s):
    user_id, app, _ = add(s, "admin", app=True)
    for _ in range(2):
        token = challenge(s, user_id, ip="198.51.100.9")  # the right password each time
        for _ in range(5):
            code_step(s, token, wrong(app), ip="198.51.100.9")
    assert password_step(s, user_id, ip="198.51.100.9")[0] == 429
    # Only from there: the owner still gets in.
    assert code_step(s, challenge(s, user_id), app.code())[0] == 200


# TC-ACC-28
def test_a_lockout_covers_an_open_challenge(s):
    user_id, app, _ = add(s, "admin", app=True)
    token = challenge(s, user_id)
    for _ in range(10):
        password_step(s, user_id, password="wrong")
    assert code_step(s, token, app.code())[0] == 429


def spread_guesses(s, user_id, app, count):
    done = 0
    for i in range(count):
        if i % 5 == 0:
            token = challenge(s, user_id, ip=f"198.51.100.{i}")
        code_step(s, token, wrong(app), ip=f"198.51.100.{i - i % 5}")
        done += 1
    return done


# TC-ACC-28
def test_wrong_codes_from_many_addresses_stop_app_codes_but_not_recovery_codes(s):
    user_id, app, codes = add(s, "admin", app=True)
    spread_guesses(s, user_id, app, 20)
    assert notes(s) == ["second_factor_guessing"]
    status, detail, _ = code_step(s, challenge(s, user_id), app.code())
    assert status == 429 and "recovery code" in detail
    assert (
        code_step(s, challenge(s, user_id), codes[0])[0] == 200
    )  # the owner isn't locked out
    s.clock.now += second_factor.WRONG_CODES_WINDOW
    assert code_step(s, challenge(s, user_id), app.code())[0] == 200


# TC-ACC-28
def test_a_stranger_without_the_password_cannot_use_up_the_code_limit(s):
    user_id, app, _ = add(s, "admin", app=True)
    for i in range(60):
        password_step(s, user_id, password="wrong", ip=f"198.51.100.{i}")
        code_step(s, "y" * 43, "000000", ip=f"198.51.100.{i}")
    assert code_step(s, challenge(s, user_id), app.code())[0] == 200


# --- a password reset ------------------------------------------------------------------------


def reset_password(s, user_id, password):
    asyncio.run(s.redis.set("pwd_reset_tkn:t", account(s, user_id)["email"], ex=600))
    body = password_reset.ResetPasswordRequest(reset_token="t", new_password=password)
    assert (
        call(password_reset.reset_password, body, request(), db=s.db, redis=s.redis)[0]
        == 200
    )


# TC-ACC-31
def test_a_password_reset_keeps_the_second_factor(s):
    user_id, app, _ = add(s, "admin", app=True)
    before = copy.deepcopy(account(s, user_id)["mfa"])
    open_challenge = challenge(s, user_id)
    reset_password(s, user_id, "Another-horse-2")
    assert account(s, user_id)["mfa"] == before and s.db.sessions.docs == []
    # A sign-in begun with the old password can't be finished.
    assert code_step(s, open_challenge, app.code())[0] == 401
    status, answer, jar = password_step(s, user_id, password="Another-horse-2")
    assert (status, answer.second_step) == (200, "code") and not jar


# TC-ACC-31
def test_a_password_reset_gives_no_new_guesses(s):
    user_id, app, _ = add(s, "admin", app=True)
    spread_guesses(s, user_id, app, 20)
    reset_password(s, user_id, PASSWORD)
    assert code_step(s, challenge(s, user_id), app.code())[0] == 429


# --- recovery codes ------------------------------------------------------------------------


# TC-ACC-29
@pytest.mark.parametrize(
    "typed",
    [
        str,
        str.lower,
        lambda c: c.replace("-", ""),
        lambda c: f" {c.replace('-', ' ')} ",
    ],
)
def test_a_recovery_code_signs_in_once(s, typed):
    user_id, _, codes = add(s, "admin", app=True)
    assert code_step(s, challenge(s, user_id), typed(codes[3]))[0] == 200
    assert code_step(s, challenge(s, user_id), codes[3])[0] == 400
    assert second_factor.recovery_codes_left(account(s, user_id)) == 9
    assert notes(s) == ["recovery_code_used"]
    assert code_step(s, challenge(s, user_id), codes[4])[0] == 200


# TC-ACC-29
def test_a_recovery_code_sent_twice_at_once_starts_one_session(s):
    user_id, _, codes = add(s, "admin", app=True)
    tokens = [challenge(s, user_id) for _ in range(3)]

    async def together():
        return await asyncio.gather(
            *(
                acall(
                    routes.login_with_code,
                    CodeRequest(challenge=t, code=codes[0]),
                    request(),
                    Response(),
                    db=s.db,
                    redis=s.redis,
                )
                for t in tokens
            )
        )

    assert sorted(status for status, _ in asyncio.run(together())) == [200, 400, 400]


# TC-ACC-29
def test_recovery_codes_still_work_when_the_key_is_lost(s, monkeypatch):
    user_id, app, codes = add(s, "admin", app=True)
    monkeypatch.setattr(second_factor, "_fernet", Fernet(Fernet.generate_key()))
    assert code_step(s, challenge(s, user_id), app.code())[0] == 503
    assert code_step(s, challenge(s, user_id), codes[0])[0] == 200


# --- settings, signed in ---------------------------------------------------------------------


def settings_call(s, route, claims, body=None):
    args = {"claims": claims, "db": s.db}
    if body is None:
        return call(route, **args)
    return call(route, body, request(), redis=s.redis, **args)


def turn_on(s, claims, **body):
    status, step = settings_call(
        s, routes.start_setup, claims, SetupRequest(password=PASSWORD, **body)
    )
    assert status == 200, step
    app = App(base64.b32decode(step.secret), s.clock)
    status, answer = settings_call(
        s,
        routes.confirm_setup,
        claims,
        CodeRequest(challenge=step.challenge, code=app.code()),
    )
    s.clock.now += 60
    return status, answer, app


# TC-ACC-32
def test_an_author_turns_it_on_and_off(s):
    user_id, _, _ = add(s, "author")
    claims, here = signed_in(s, user_id)
    _, elsewhere = signed_in(s, user_id)
    assert settings_call(s, routes.second_factor_status, claims)[1].model_dump() == {
        "enabled": False,
        "required": False,
        "enrolled_at": None,
        "recovery_codes_left": 0,
    }
    status, answer, app = turn_on(s, claims)
    assert status == 200 and len(answer.recovery_codes) == 10
    assert (
        refresh(s, here) == 200 and refresh(s, elsewhere) == 401
    )  # other devices sign in again
    assert [p["session_id"] for t, p in s.sent if t == "session.ended"] != [None]
    assert (
        settings_call(s, routes.second_factor_status, claims)[1].recovery_codes_left
        == 10
    )
    assert password_step(s, user_id)[1].second_step == "code"
    assert (
        settings_call(
            s,
            routes.disable,
            claims,
            PasswordAndCode(password=PASSWORD, code=app.code()),
        )[0]
        == 200
    )
    assert (
        "mfa" not in account(s, user_id) and password_step(s, user_id)[1].access_token
    )
    assert notes(s) == ["second_factor_on", "second_factor_off"]


# TC-ACC-32
@pytest.mark.parametrize("role", ["admin", "editor"])
def test_a_role_that_must_have_one_cannot_turn_it_off(s, role):
    user_id, app, _ = add(s, role, app=True)
    claims, _ = signed_in(s, user_id, app)
    assert (
        settings_call(
            s,
            routes.disable,
            claims,
            PasswordAndCode(password=PASSWORD, code=app.code()),
        )[0]
        == 403
    )
    assert account(s, user_id)["mfa"]


# TC-ACC-32
@pytest.mark.parametrize(
    "route", [routes.disable, routes.new_recovery_codes, routes.start_setup]
)
@pytest.mark.parametrize("password,good_code", [("wrong", True), (PASSWORD, False)])
def test_changes_need_the_password_and_a_code(s, route, password, good_code):
    user_id, app, _ = add(s, "author", app=True)
    claims, _ = signed_in(s, user_id, app)
    before = copy.deepcopy(account(s, user_id)["mfa"]["recovery_codes"])
    body = SetupRequest if route is routes.start_setup else PasswordAndCode
    code = app.code() if good_code else wrong(app)
    assert settings_call(s, route, claims, body(password=password, code=code))[0] == 400
    assert account(s, user_id)["mfa"]["recovery_codes"] == before
    assert int(s.redis.data[f"login_fail:{user_id}:203.0.113.7"][0]) == 1


# TC-ACC-32
def test_replacing_the_app_needs_a_code_and_stops_the_old_one(s):
    user_id, old, codes = add(s, "admin", app=True)
    claims, _ = signed_in(s, user_id, old)
    assert (
        settings_call(s, routes.start_setup, claims, SetupRequest(password=PASSWORD))[0]
        == 400
    )
    status, answer, new = turn_on(
        s, claims, code=codes[0]
    )  # the phone is lost: a recovery code does
    assert status == 200
    assert code_step(s, challenge(s, user_id), old.code())[0] == 400
    assert code_step(s, challenge(s, user_id), codes[1])[0] == 400
    assert code_step(s, challenge(s, user_id), new.code())[0] == 200


# TC-ACC-29
def test_new_recovery_codes_replace_the_old(s):
    user_id, app, old = add(s, "editor", app=True)
    claims, _ = signed_in(s, user_id, app)
    status, answer = settings_call(
        s,
        routes.new_recovery_codes,
        claims,
        PasswordAndCode(password=PASSWORD, code=app.code()),
    )
    assert status == 200 and not set(answer.recovery_codes) & set(old)
    assert code_step(s, challenge(s, user_id), old[0])[0] == 400
    assert code_step(s, challenge(s, user_id), answer.recovery_codes[0])[0] == 200


# TC-ACC-32
def test_a_setup_belongs_to_the_session_that_started_it(s):
    mine, _, _ = add(s, "author")
    other, _, _ = add(s, "author")
    claims, _ = signed_in(s, mine)
    others, _ = signed_in(s, other)
    _, step = settings_call(
        s, routes.start_setup, claims, SetupRequest(password=PASSWORD)
    )
    app = App(base64.b32decode(step.secret), s.clock)
    body = CodeRequest(challenge=step.challenge, code=app.code())
    for stranger in (
        others,
        {**claims, "sid": "another"},
        {**others, "sid": claims["sid"]},
    ):
        assert settings_call(s, routes.confirm_setup, stranger, body)[0] == 409
    # nor can it start a session
    assert (
        code_step(s, step.challenge, app.code(), route=routes.login_with_setup)[0]
        == 401
    )
    assert settings_call(s, routes.confirm_setup, claims, body)[0] == 200


# --- resets -------------------------------------------------------------------------------------


# TC-ACC-33
def test_an_admin_resets_someone_elses(s):
    boss, app, _ = add(s, "admin", app=True)
    lost, phone, codes = add(s, "editor", app=True)
    claims, _ = signed_in(s, boss, app)
    _, theirs = signed_in(s, lost, phone)
    s.sent.clear()
    assert (
        settings_call(s, routes.reset, claims, ResetRequest(user_id=str(lost)))[0]
        == 200
    )
    assert "mfa" not in account(s, lost) and refresh(s, theirs) == 401
    assert (
        "email.account_notice",
        {"email": account(s, lost)["email"], "kind": "second_factor_reset"},
    ) in s.sent
    assert password_step(s, lost)[1].second_step == "setup"  # not a way in without one
    event = next(e for e in s.logged if e["event"] == "second_factor_reset")
    assert (event["user_id"], event["by"]) == (str(lost), str(boss))
    [entry] = s.db.audit_log.docs
    assert (entry["action"], entry["target_id"], entry["actor_id"]) == (
        "user.second_factor_reset",
        str(lost),
        boss,
    )
    assert (
        settings_call(s, routes.reset, claims, ResetRequest(user_id=str(lost)))[0]
        == 409
    )
    assert (
        settings_call(s, routes.reset, claims, ResetRequest(user_id="0" * 24))[0] == 404
    )


# TC-ACC-33
def test_nobody_resets_their_own(s):
    user_id, app, _ = add(s, "admin", app=True)
    claims, _ = signed_in(s, user_id, app)
    assert (
        settings_call(s, routes.reset, claims, ResetRequest(user_id=str(user_id)))[0]
        == 400
    )
    assert account(s, user_id)["mfa"]


# TC-ACC-33
@pytest.mark.parametrize("role", ["editor", "author", "viewer", "student"])
def test_only_admins_reset(s, role):
    user_id, app, _ = add(s, role, app=True)
    target, _, _ = add(s, "admin", app=True)
    claims, _ = signed_in(s, user_id, app)
    assert (
        settings_call(s, routes.reset, claims, ResetRequest(user_id=str(target)))[0]
        == 403
    )
    assert account(s, target)["mfa"]


# TC-ACC-33
def test_an_admin_demoted_meanwhile_resets_nobody(s):
    boss, app, _ = add(s, "admin", app=True)
    target, _, _ = add(s, "editor", app=True)
    claims, _ = signed_in(s, boss, app)
    account(s, boss)["role"] = "author"
    assert (
        settings_call(s, routes.reset, claims, ResetRequest(user_id=str(target)))[0]
        == 403
    )


# TC-ACC-33
def test_the_command_for_the_last_admin(s, monkeypatch):
    user_id, app, _ = add(s, "admin", app=True)
    _, token = signed_in(s, user_id, app)
    email = account(s, user_id)["email"]
    monkeypatch.setattr(command.mongodb, "get_db", lambda: s.db)
    monkeypatch.setattr(command.redis, "get_redis", lambda: s.redis)
    monkeypatch.setattr(command.producer, "publish", sessions.publish)
    monkeypatch.setattr("builtins.input", lambda _: "no")
    assert asyncio.run(command.run(email, False)) == "Nothing changed."
    assert account(s, user_id)["mfa"]
    assert "No account" in asyncio.run(command.run("nobody@example.com", True))
    assert asyncio.run(command.run(email, True)) is None
    assert (
        refresh(s, token) == 401 and password_step(s, user_id)[1].second_step == "setup"
    )
    assert notes(s)[-1] == "second_factor_reset"
    [entry] = s.db.audit_log.docs
    assert (entry["target_id"], entry["actor_id"]) == (str(user_id), None)
    assert "no second factor" in asyncio.run(command.run(email, True))


# --- nothing secret in logs or e-mails -----------------------------------------------------------


# TC-ACC-34
def test_logs_and_events_hold_no_secrets_or_codes(s):
    user_id, _, _ = add(s, "admin")
    _, step, _ = password_step(s, user_id)
    app = App(base64.b32decode(step.secret), s.clock)
    first, bad = app.code(), wrong(app)
    code_step(s, step.challenge, bad, route=routes.login_with_setup)
    _, answer, _ = code_step(s, step.challenge, first, route=routes.login_with_setup)
    s.clock.now += 60
    token, code = challenge(s, user_id), app.code()
    code_step(s, token, bad)
    code_step(s, token, code)
    code_step(s, challenge(s, user_id), answer.recovery_codes[0])
    assert {
        "second_step_asked",
        "second_factor_enabled",
        "second_factor_failed",
        "second_factor_used",
        "recovery_code_used",
    } <= {e["event"] for e in s.logged}
    everything = str(s.logged) + str(s.sent)
    for secret in (
        step.secret,
        step.challenge,
        token,
        first,
        bad,
        code,
        PASSWORD,
        *answer.recovery_codes,
        answer.recovery_codes[0].replace("-", ""),
    ):
        assert secret not in everything
