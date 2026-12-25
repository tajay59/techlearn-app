"""POST /api/v1/auth/login with each kind of stored hash, against an
in-memory users collection and Redis."""

import asyncio
from types import SimpleNamespace

import bcrypt
import pytest
from fakes import Collection, find_by_address
from fastapi import BackgroundTasks, HTTPException, Response

from routers.auth import login as login_route
from utils.passwords import hash_password_sync

PASSWORD = "correct horse battery"


class Users:
    def __init__(self, docs):
        self.docs = docs

    def _match(self, doc, filter):
        return all(doc.get(k) == v for k, v in filter.items())

    async def find_one(self, filter):
        return next((d for d in self.docs if self._match(d, filter)), None)

    def find(self, filter, projection=None, collation=None):
        return find_by_address(self.docs, filter)

    async def update_one(self, filter, update):
        doc = await self.find_one(filter)
        if doc:
            doc.update(update.get("$set", {}))

        class Result:
            modified_count = int(doc is not None)

        return Result()


class Redis:
    def __init__(self):
        self.data = {}

    async def incr(self, key):
        self.data[key] = int(self.data.get(key, 0)) + 1
        return self.data[key]

    async def expire(self, key, seconds):
        return True

    async def ttl(self, key):
        return 60

    async def get(self, key):
        return self.data.get(key)

    async def delete(self, key):
        self.data.pop(key, None)

    def pipeline(self):
        redis = self

        class Pipe:
            def __init__(self):
                self.calls = []

            def incr(self, key):
                self.calls.append(key)

            def expire(self, key, seconds):
                pass

            async def execute(self):
                for key in self.calls:
                    await redis.incr(key)

        return Pipe()


@pytest.fixture
def stack():
    users = Users([])
    db = SimpleNamespace(users=users, sessions=Collection())
    return users, SimpleNamespace(db=db, redis=Redis())


def user(stored):
    return {
        "_id": "u1",
        "email": "reader@example.com",
        "role": "student",
        "is_active": True,
        "hashed_password": stored,
    }


def login(client, password=PASSWORD, email="reader@example.com"):
    """The route as FastAPI calls it, then its background tasks, as after the
    response. Returns the status code."""

    async def run():
        request = SimpleNamespace(
            headers={}, client=SimpleNamespace(host="203.0.113.7")
        )
        tasks = BackgroundTasks()
        try:
            await login_route(
                request,
                Response(),
                tasks,
                SimpleNamespace(username=email, password=password),
                db=client.db,
                redis=client.redis,
            )
        except HTTPException as exc:
            return exc.status_code
        await tasks()
        return 200

    return asyncio.run(run())


def test_bcrypt_user_signs_in_and_is_upgraded_to_argon2id(stack):
    users, client = stack
    old = bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt(rounds=4)).decode()
    users.docs.append(user(old))
    assert login(client) == 200
    assert users.docs[0]["hashed_password"].startswith(
        "$argon2id$v=19$m=65536,t=3,p=4$"
    )
    # and the new hash works for the next sign-in
    assert login(client) == 200


def test_argon2id_user_signs_in_and_keeps_the_hash(stack):
    users, client = stack
    current = hash_password_sync(PASSWORD)
    users.docs.append(user(current))
    assert login(client) == 200
    assert users.docs[0]["hashed_password"] == current


@pytest.mark.parametrize("stored", ["bcrypt", "argon2id"])
def test_wrong_password_is_refused_and_the_hash_kept(stack, stored):
    users, client = stack
    h = (
        bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt(rounds=4)).decode()
        if stored == "bcrypt"
        else hash_password_sync(PASSWORD)
    )
    users.docs.append(user(h))
    assert login(client, password="wrong password") == 401
    assert users.docs[0]["hashed_password"] == h


def test_unknown_address_and_account_without_password_are_refused(stack):
    users, client = stack
    users.docs.append(user(""))
    assert login(client) == 401
    assert login(client, email="nobody@example.com") == 401
