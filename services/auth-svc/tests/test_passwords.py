"""Password hashes (TRD SEC-2, SEC-10): Argon2id for new ones, bcrypt still
checked, and old hashes upgraded at sign-in."""

import asyncio
import time
from typing import Any

import bcrypt
import pytest
from argon2 import PasswordHasher

from utils import passwords
from utils.passwords import (
    hash_password,
    hash_password_sync,
    upgrade_hash,
    verify_password,
    verify_password_sync,
)

PASSWORD = "correct horse battery"


@pytest.fixture(scope="module")
def bcrypt_hash():
    return bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt(rounds=4)).decode()


@pytest.fixture(scope="module")
def argon2_hash():
    return hash_password_sync(PASSWORD)


def test_new_hashes_are_argon2id_with_the_trd_parameters(argon2_hash):
    assert argon2_hash.startswith("$argon2id$v=19$m=65536,t=3,p=4$")


def test_argon2id_hash_verifies_and_needs_no_rehash(argon2_hash):
    assert verify_password_sync(PASSWORD, argon2_hash) == (True, False)


def test_wrong_password_fails_for_either_hash(argon2_hash, bcrypt_hash):
    assert verify_password_sync("wrong", argon2_hash) == (False, False)
    assert verify_password_sync("wrong", bcrypt_hash) == (False, False)


def test_bcrypt_hash_verifies_and_asks_for_a_rehash(bcrypt_hash):
    assert verify_password_sync(PASSWORD, bcrypt_hash) == (True, True)


def test_weaker_argon2_settings_ask_for_a_rehash():
    weak = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1).hash(PASSWORD)
    assert verify_password_sync(PASSWORD, weak) == (True, True)


@pytest.mark.parametrize(
    "stored", ["", "plain-text", "$2b$12$damaged", "$argon2id$damaged"]
)
def test_empty_unknown_or_damaged_hash_never_matches(stored):
    assert verify_password_sync(PASSWORD, stored) == (False, False)


def test_long_password_against_bcrypt_fails_without_an_error(bcrypt_hash):
    assert verify_password_sync("é" * 72, bcrypt_hash) == (False, False)


def test_bcrypt_setting_writes_bcrypt_and_never_downgrades(
    monkeypatch, argon2_hash, bcrypt_hash
):
    monkeypatch.setenv("PASSWORD_HASH", "bcrypt")
    written = hash_password_sync(PASSWORD)
    assert written.startswith("$2b$12$")
    assert verify_password_sync(PASSWORD, written) == (True, False)
    assert verify_password_sync(PASSWORD, bcrypt_hash) == (True, False)
    assert verify_password_sync(PASSWORD, argon2_hash) == (True, False)


def test_no_stored_hash_still_does_the_work_of_a_check():
    started = time.perf_counter()
    assert asyncio.run(verify_password(PASSWORD, None)) == (False, False)
    assert time.perf_counter() - started > 0.01


def test_at_most_two_hashes_run_at_once(monkeypatch):
    running = peak = 0

    def slow_hash(password):
        nonlocal running, peak
        running += 1
        peak = max(peak, running)
        time.sleep(0.05)
        running -= 1
        return "hash"

    monkeypatch.setattr(passwords, "hash_password_sync", slow_hash)

    async def many():
        return await asyncio.gather(*(hash_password(PASSWORD) for _ in range(6)))

    assert asyncio.run(many()) == ["hash"] * 6
    assert peak == 2


class FakeUsers:
    def __init__(self, doc, fail=False):
        self.doc, self.fail, self.filters = doc, fail, []

    async def update_one(self, filter, update):
        self.filters.append(filter)
        if self.fail:
            raise RuntimeError("database unavailable")
        matched = all(self.doc.get(k) == v for k, v in filter.items())
        if matched:
            self.doc.update(update["$set"])

        class Result:
            modified_count = int(matched)

        return Result()


def test_upgrade_replaces_the_old_hash(bcrypt_hash):
    users: Any = FakeUsers({"_id": 1, "hashed_password": bcrypt_hash})
    assert asyncio.run(upgrade_hash(users, 1, bcrypt_hash, PASSWORD)) is True
    assert users.filters == [{"_id": 1, "hashed_password": bcrypt_hash}]
    assert users.doc["hashed_password"].startswith("$argon2id$")
    assert verify_password_sync(PASSWORD, users.doc["hashed_password"]) == (True, False)


def test_upgrade_leaves_a_hash_changed_meanwhile(bcrypt_hash):
    users: Any = FakeUsers({"_id": 1, "hashed_password": "$argon2id$set-by-a-reset"})
    assert asyncio.run(upgrade_hash(users, 1, bcrypt_hash, PASSWORD)) is False
    assert users.doc["hashed_password"] == "$argon2id$set-by-a-reset"


def test_failed_upgrade_does_not_raise(bcrypt_hash):
    logged = []

    class Log:
        def warning(self, event, **kw):
            logged.append(event)

    users: Any = FakeUsers({"_id": 1, "hashed_password": bcrypt_hash}, fail=True)
    assert asyncio.run(upgrade_hash(users, 1, bcrypt_hash, PASSWORD, Log())) is False
    assert logged == ["password_rehash_failed"]
