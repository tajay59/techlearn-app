"""Password hashes: Argon2id for new ones, and the bcrypt hashes stored before.

New hashes use Argon2id with 64 MiB of memory, 3 passes and 4 lanes: RFC
9106's second recommended profile, as TRD SEC-2 sets. A bcrypt hash still
verifies, and `verify_password` says when a hash should be replaced, so it
is upgraded when its owner next signs in.

Hashing runs in a worker thread, so it doesn't hold up other requests, and
at most two run at once in a process (TRD SEC-10): 128 MiB at most, which
the shared server's memory limits allow for.

`PASSWORD_HASH=bcrypt` writes bcrypt hashes instead, for a deploy that must
stay able to go back to a version that reads only bcrypt. Argon2id hashes
still verify then, and are never downgraded.

A copy of auth-svc/utils/passwords.py, which signs in and upgrades hashes;
user-svc only creates users. Keep the two the same until the shared package
(roadmap P1-4) takes them.
"""

from __future__ import annotations

import asyncio
import os
from typing import Any

import bcrypt
from argon2 import PasswordHasher, profiles
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from pymongo.asynchronous.collection import AsyncCollection

BCRYPT_ROUNDS = 12
PROFILE = profiles.RFC_9106_LOW_MEMORY  # Argon2id, t=3, m=64 MiB, p=4
_ARGON2 = PasswordHasher.from_parameters(PROFILE)
_BCRYPT_PREFIXES = ("$2a$", "$2b$", "$2y$")
_SLOTS = asyncio.Semaphore(2)


def scheme() -> str:
    """The scheme new hashes use: "argon2id" unless PASSWORD_HASH says "bcrypt"."""
    return (
        "bcrypt"
        if os.environ.get("PASSWORD_HASH", "").strip().lower() == "bcrypt"
        else "argon2id"
    )


def hash_password_sync(password: str) -> str:
    if scheme() == "bcrypt":
        return bcrypt.hashpw(
            password.encode(), bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
        ).decode()
    return _ARGON2.hash(password)


def verify_password_sync(password: str, stored: str) -> tuple[bool, bool]:
    """(matches, should be rehashed). An empty or unknown hash never matches."""
    if stored.startswith("$argon2"):
        try:
            _ARGON2.verify(stored, password)
        except VerifyMismatchError, VerificationError, InvalidHashError:
            return False, False
        return True, scheme() == "argon2id" and _ARGON2.check_needs_rehash(stored)
    if stored.startswith(_BCRYPT_PREFIXES):
        try:
            ok = bcrypt.checkpw(password.encode(), stored.encode())
        except ValueError:  # a password over bcrypt's 72 bytes, or a damaged hash
            return False, False
        return ok, ok and scheme() == "argon2id"
    return False, False


# Checked when there is no stored hash, so an unknown address takes as long
# as a wrong password.
_DUMMY_HASH = _ARGON2.hash("not a password")


async def in_hash_slot(work, *args):
    """Run hashing work in a thread, in one of the two slots."""
    async with _SLOTS:
        return await asyncio.to_thread(work, *args)


async def hash_password(password: str) -> str:
    return await in_hash_slot(hash_password_sync, password)


async def verify_password(password: str, stored: str | None) -> tuple[bool, bool]:
    """(matches, should be rehashed). Always does the work of one check."""
    async with _SLOTS:
        if not stored:
            await asyncio.to_thread(verify_password_sync, password, _DUMMY_HASH)
            return False, False
        return await asyncio.to_thread(verify_password_sync, password, stored)


async def upgrade_hash(
    users: AsyncCollection[Any],
    user_id: Any,
    old_hash: str,
    password: str,
    log: Any = None,
) -> bool:
    """Replace a user's hash with a new one, only if it is still `old_hash`
    (a password reset meanwhile wins). Never raises: a sign-in has already
    succeeded, and the old hash keeps working."""
    try:
        new_hash = await hash_password(password)
        result = await users.update_one(
            {"_id": user_id, "hashed_password": old_hash},
            {"$set": {"hashed_password": new_hash}},
        )
        return bool(getattr(result, "modified_count", 0))
    except Exception as exc:  # noqa: BLE001 - must not fail the sign-in
        if log is not None:
            log.warning("password_rehash_failed", error=type(exc).__name__)
        return False
