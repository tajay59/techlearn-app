"""What is remembered between a right password and the code that must follow
(TRD SEC-9, ADR-0031).

A challenge is a random value that the browser holds and a record in Redis.
It is not a session: no cookie, no access token, and it opens nothing but the
one route that finishes it. It ends after some minutes, after some wrong codes,
and when it has been used.

Kinds: `code` (sign in with the second factor), `setup` (set one up before the
first session, for a role that must have one) and `change` (set one up, or
replace it, while signed in).
"""

import hashlib
import json
import secrets

from config import settings
from utils import second_factor

PREFIX = "mfa_challenge:"
TRIES_PREFIX = "mfa_challenge_tries:"
# A setup's code protects nothing yet, so a phone with a wrong clock gets more
# goes at it before the QR code must be scanned again.
MAX_TRIES = {"code": 5, "setup": 10, "change": 10}


def lifetime(kind: str) -> int:
    return (
        settings.second_factor_code_seconds
        if kind == "code"
        else settings.second_factor_setup_seconds
    )


def _id(token: str) -> str:
    # Redis keeps only a hash, as MongoDB does for refresh tokens.
    return hashlib.sha256(token.encode()).hexdigest()


def password_mark(user: dict) -> str:
    """Changes with the password, so a password reset voids open challenges."""
    return hashlib.sha256((user.get("hashed_password") or "").encode()).hexdigest()


async def start(
    redis, user: dict, kind: str, session_id: str | None = None
) -> tuple[str, bytes | None]:
    """(the challenge, the new app secret if it is for a setup)."""
    token = secrets.token_urlsafe(32)
    secret = None if kind == "code" else second_factor.new_secret()
    record = {
        "kind": kind,
        "user_id": str(user["_id"]),
        "session_id": session_id,
        "password": password_mark(user),
        "secret_enc": second_factor.encrypt(secret) if secret else None,
        "replaces": (user.get("mfa") or {}).get("totp_secret_enc"),
    }
    await redis.set(f"{PREFIX}{_id(token)}", json.dumps(record), ex=lifetime(kind))
    return token, secret


async def find(redis, token: str, kind: str) -> dict | None:
    raw = await redis.get(f"{PREFIX}{_id(token)}")
    record = json.loads(raw) if raw else None
    return record if record and record["kind"] == kind else None


async def count_try(redis, token: str, kind: str) -> int:
    """Count an attempt, before its code is checked. Returns how many are left
    after it; below 0, this one is too many and the challenge is over."""
    key = f"{TRIES_PREFIX}{_id(token)}"
    await redis.set(key, 0, ex=lifetime(kind), nx=True)
    left = MAX_TRIES[kind] - await redis.incr(key)
    if left < 0:
        await drop(redis, token)
    return left


async def drop(redis, token: str) -> bool:
    """End a challenge. True for exactly one caller: the one that used it."""
    return bool(await redis.delete(f"{PREFIX}{_id(token)}"))
