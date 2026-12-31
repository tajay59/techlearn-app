"""Sign-up doesn't reveal accounts (Security model SD-11), asks for the age
confirmation (SD-12), and the sign-in lockout counts per account and address
(SC-2). Against in-memory MongoDB and Redis stand-ins."""

import asyncio
from types import SimpleNamespace

import bcrypt
import pytest
from fakes import Collection, find_by_address, request
from fastapi import BackgroundTasks, HTTPException, Response

import routers.register as register
import utils.account_notices as notices
import utils.sessions as sessions
from routers.auth import login as login_route

PASSWORD = "Correct-horse-1"


class Users:
    def __init__(self, docs=None):
        self.docs = docs or []

    async def find_one(self, filter, projection=None):
        def match(doc, f):
            if "$or" in f:
                return any(match(doc, sub) for sub in f["$or"])
            return all(doc.get(k) == v for k, v in f.items())

        return next((d for d in self.docs if match(d, filter)), None)

    def find(self, filter, projection=None, collation=None):
        return find_by_address(self.docs, filter)

    async def insert_one(self, doc):
        doc = {"_id": f"u{len(self.docs) + 1}", **doc}
        self.docs.append(doc)
        return SimpleNamespace(inserted_id=doc["_id"])

    async def update_one(self, filter, update):
        return SimpleNamespace(modified_count=0)


class Settings:
    async def find_one(self, filter, projection=None):
        return {"open_registration": True}


class Redis:
    """Enough of redis.asyncio for these routes. The per-address sign-in rate
    limit (5 a minute) always passes, so the lockout itself is what's tested."""

    def __init__(self):
        self.data = {}

    async def incr(self, key):
        if key.startswith("login_rl:"):
            return 1
        self.data[key] = int(self.data.get(key, 0)) + 1
        return self.data[key]

    async def expire(self, key, seconds):
        return True

    async def ttl(self, key):
        return 60 if key in self.data else -2

    async def get(self, key):
        return self.data.get(key)

    async def set(self, key, value, ex=None, nx=False):
        if nx and key in self.data:
            return None
        self.data[key] = value
        return True

    async def setex(self, key, seconds, value):
        self.data[key] = value

    async def delete(self, *keys):
        for key in keys:
            self.data.pop(key, None)

    def pipeline(self):
        redis, calls = self, []

        class Pipe:
            def incr(self, key):
                calls.append(("incr", key))

            def expire(self, key, seconds):
                pass

            def setex(self, key, seconds, value):
                calls.append(("setex", key, value))

            async def execute(self):
                for call in calls:
                    if call[0] == "incr":
                        await redis.incr(call[1])
                    else:
                        await redis.setex(call[1], 0, call[2])

        return Pipe()


@pytest.fixture
def stack(monkeypatch):
    sent = []

    async def publish(topic, payload):
        sent.append((topic, payload))

    monkeypatch.setattr(register, "publish", publish)
    monkeypatch.setattr(notices, "publish", publish)
    monkeypatch.setattr(sessions, "publish", publish)
    users = Users()
    return SimpleNamespace(
        users=users,
        sent=sent,
        redis=Redis(),
        db=SimpleNamespace(
            users=users, platform_settings=Settings(), sessions=Collection()
        ),
    )


def pre(s, **fields):
    body = {
        "username": "newreader",
        "email": "new@example.com",
        "password": PASSWORD,
        "age_confirmed": True,
        **fields,
    }

    async def run():
        try:
            return 202, await register.pre_register(
                register.PreRegisterRequest(**body), db=s.db, redis=s.redis
            )
        except HTTPException as exc:
            return exc.status_code, exc.detail

    return asyncio.run(run())


def existing(s, email="owner@example.com", username="owner"):
    s.users.docs.append(
        {
            "_id": "u0",
            "email": email,
            "username": username,
            "role": "student",
            "is_active": True,
            "hashed_password": bcrypt.hashpw(
                PASSWORD.encode(), bcrypt.gensalt(rounds=4)
            ).decode(),
        }
    )


# --- sign-up: the same answer for a registered address -----------------------


def test_registered_address_gets_the_same_answer_and_a_note_instead_of_a_code(stack):
    existing(stack)
    new = pre(stack)
    taken = pre(stack, email="owner@example.com", username="someoneelse")
    assert (
        taken == new == (202, {"detail": "emailSent", "ttl": register.REG_EXPIRE_SEC})
    )
    # Nothing pending, no code for the registered address; the owner gets the note.
    assert not [
        k
        for k in stack.redis.data
        if k.endswith("owner@example.com")
        and k.startswith("reg_")
        and not k.startswith("reg_exists_notice:")
    ]
    assert (
        "email.account_notice",
        {"email": "owner@example.com", "kind": "account_exists"},
    ) in stack.sent
    assert [t for t, p in stack.sent if p["email"] == "owner@example.com"] == [
        "email.account_notice"
    ]
    # The new address got a code.
    assert any(
        t == "email.otp" and p["email"] == "new@example.com" for t, p in stack.sent
    )
    assert stack.redis.data.get("reg_otp:new@example.com")


def test_note_goes_out_at_most_once_per_interval(stack):
    existing(stack)
    for _ in range(3):
        assert pre(stack, email="owner@example.com", username="someoneelse")[0] == 202
    assert [t for t, _ in stack.sent] == ["email.account_notice"]


def test_taken_username_is_still_reported_and_names_only_the_username(stack):
    existing(stack)
    assert pre(stack, username="owner") == (409, "Username already taken")
    # Also when the address is the owner's own: the username decides first.
    assert pre(stack, username="owner", email="owner@example.com") == (
        409,
        "Username already taken",
    )
    assert stack.sent == []


# --- sign-up: 16 or older --------------------------------------------------


@pytest.mark.parametrize("fields", [{"age_confirmed": False}, {"age_confirmed": None}])
def test_sign_up_without_the_age_confirmation_is_refused(stack, fields):
    if fields["age_confirmed"] is None:
        fields = {}
        body = {
            "username": "newreader",
            "email": "new@example.com",
            "password": PASSWORD,
        }
        status, detail = asyncio.run(_pre_raw(stack, body))
    else:
        status, detail = pre(stack, **fields)
    assert status == 422 and "16 or older" in detail
    assert stack.sent == [] and stack.redis.data == {}


async def _pre_raw(s, body):
    try:
        return 202, await register.pre_register(
            register.PreRegisterRequest(**body), db=s.db, redis=s.redis
        )
    except HTTPException as exc:
        return exc.status_code, exc.detail


def test_new_account_records_the_confirmation_not_a_birth_date(stack):
    assert pre(stack)[0] == 202
    otp = stack.redis.data["reg_otp:new@example.com"]
    asyncio.run(
        register.verify_register(
            register.VerifyRegisterRequest(email="new@example.com", otp=otp),
            request(),
            Response(),
            db=stack.db,
            redis=stack.redis,
        )
    )
    [doc] = stack.users.docs
    assert doc["age_confirmed_at"] is not None
    assert not {"birth_date", "date_of_birth", "dob", "age"} & set(doc)
    assert [session["user_id"] for session in stack.db.sessions.docs] == [
        doc["_id"]
    ]  # and it is signed in


# --- sign-in lockout: per account and address -----------------------------------


def login(s, ip, password=PASSWORD, email="owner@example.com"):
    async def run():
        try:
            await login_route(
                request(ip),
                Response(),
                BackgroundTasks(),
                SimpleNamespace(username=email, password=password),
                db=s.db,
                redis=s.redis,
            )
        except HTTPException as exc:
            return exc.status_code
        return 200

    return asyncio.run(run())


def test_failures_from_one_address_lock_only_that_address(stack):
    existing(stack)
    for _ in range(10):
        assert login(stack, "198.51.100.9", password="wrong") == 401
    assert (
        login(stack, "198.51.100.9") == 429
    )  # locked from there, even with the right password
    assert login(stack, "203.0.113.7") == 200  # the owner, elsewhere, still signs in


def test_success_clears_only_its_own_address(stack):
    existing(stack)
    for ip in ("198.51.100.9", "203.0.113.7"):
        for _ in range(3):
            login(stack, ip, password="wrong")
    assert login(stack, "203.0.113.7") == 200
    keys = {k: v for k, v in stack.redis.data.items() if k.startswith("login_fail:")}
    assert keys == {"login_fail:u0:198.51.100.9": 3}


def test_daily_ceiling_emails_the_owner_once_and_does_not_lock(stack):
    existing(stack)
    # Failures spread over many addresses, so no per-address lockout applies.
    for i in range(notices.DAILY_FAILURE_CEILING + 5):
        assert login(stack, f"198.51.100.{i % 50}", password="wrong") in (401, 429)
    assert stack.sent == [
        (
            "email.account_notice",
            {"email": "owner@example.com", "kind": "failed_sign_ins"},
        )
    ]
    assert stack.redis.data["login_fail_day:u0"] == notices.DAILY_FAILURE_CEILING + 5
    assert login(stack, "203.0.113.7") == 200  # not locked
    assert (
        stack.redis.data["login_fail_day:u0"] == notices.DAILY_FAILURE_CEILING + 5
    )  # success doesn't reset it


def test_unknown_address_counts_nothing(stack):
    assert (
        login(stack, "198.51.100.9", email="nobody@example.com", password="wrong")
        == 401
    )
    assert not [k for k in stack.redis.data if k.startswith("login_fail")]
