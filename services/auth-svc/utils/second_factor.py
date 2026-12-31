"""The second factor (TRD SEC-9, ADR-0031): codes from an authenticator app
(TOTP, RFC 6238: SHA-1, 6 digits, 30 seconds) and one-time recovery codes.

What an account stores, in `users.mfa`:

- `totp_secret_enc`: the app's secret, encrypted with MFA_ENCRYPTION_KEY, which
  only this service has;
- `enrolled_at`;
- `last_step`: the 30-second step of the newest code accepted. A code is taken
  only for a later step, in one conditional update, so it works once, also when
  it is sent twice at the same moment;
- `recovery_codes`: ten of `{hash, used_at}`. The hashes are Argon2id with one
  salt for the set, so checking a code costs one hash, not ten. The codes are
  random, so a shared salt gives nothing away.
"""

import base64
import hmac
import re
import secrets
import time
from datetime import UTC, datetime

import structlog
from argon2 import extract_parameters
from argon2.low_level import Type, hash_secret
from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from cryptography.hazmat.primitives.hashes import SHA1
from cryptography.hazmat.primitives.twofactor.totp import TOTP
from fastapi import HTTPException, status

from config import settings
from techlearn_common.problems import Problem
from utils.account_notices import notify
from utils.passwords import PROFILE, in_hash_slot

log = structlog.get_logger()

# Roles that must have a second factor (ADR-0031). Everyone else may turn it on.
REQUIRED_ROLES = frozenset({"admin", "editor"})

ISSUER = "TechLearn"
STEP_SECONDS = 30
# The step before and the step after are accepted too: clocks may differ by
# up to 30 seconds.
DRIFT_STEPS = (0, -1, 1)

RECOVERY_CODES = 10
# No 0, O, 1, I, L or U: read off paper without mistakes. 10 characters are 49 bits.
RECOVERY_ALPHABET = "ABCDEFGHJKMNPQRSTVWXYZ23456789"
RECOVERY_LENGTH = 10

# Wrong app codes for one account, from every address together. Only someone
# who has the password gets this far. Beyond the limit, app codes are refused
# until the window ends; recovery codes, too long to guess, still work.
WRONG_CODES_PREFIX = "mfa_code_fail:"
WRONG_CODES_LIMIT = 20
WRONG_CODES_WINDOW = 4 * 60 * 60

# Read when the service starts: a damaged key must stop a deploy, not the first
# sign-in after it. Several keys, separated by commas: the first encrypts, all
# of them decrypt.
_fernet = MultiFernet(
    [Fernet(k.strip()) for k in settings.mfa_encryption_key.split(",") if k.strip()]
)


def is_required(role: str) -> bool:
    return role in REQUIRED_ROLES


def is_enabled(user: dict) -> bool:
    return bool((user.get("mfa") or {}).get("totp_secret_enc"))


# --- the authenticator app ---------------------------------------------------


def new_secret() -> bytes:
    return secrets.token_bytes(20)  # 160 bits, as RFC 4226 recommends


def secret_text(secret: bytes) -> str:
    """Base32, as every authenticator app takes it."""
    return base64.b32encode(secret).decode()


def _totp(secret: bytes) -> TOTP:
    return TOTP(secret, 6, SHA1(), STEP_SECONDS)


def otpauth_uri(secret: bytes, email: str) -> str:
    return _totp(secret).get_provisioning_uri(email, ISSUER)


def encrypt(secret: bytes) -> str:
    return _fernet.encrypt(secret).decode()


def decrypt(token: str) -> bytes:
    return _fernet.decrypt(token.encode())


def code_at(secret: bytes, step: int) -> str:
    return _totp(secret).generate(step * STEP_SECONDS).decode()


def matching_step(secret: bytes, code: str, after: int = -1) -> int | None:
    """The time step a code belongs to, if it is a current one later than
    `after`."""
    now = int(time.time()) // STEP_SECONDS
    for step in (now + drift for drift in DRIFT_STEPS):
        if step > after and hmac.compare_digest(code_at(secret, step), code):
            return step
    return None


# --- recovery codes ------------------------------------------------------------


def _hash_recovery(code: str, salt: bytes, params=PROFILE) -> str:
    return hash_secret(
        code.encode(),
        salt,
        time_cost=params.time_cost,
        memory_cost=params.memory_cost,
        parallelism=params.parallelism,
        hash_len=params.hash_len,
        type=Type.ID,
    ).decode()


def _new_recovery_codes() -> tuple[list[str], list[dict]]:
    codes = [
        "".join(secrets.choice(RECOVERY_ALPHABET) for _ in range(RECOVERY_LENGTH))
        for _ in range(RECOVERY_CODES)
    ]
    salt = secrets.token_bytes(PROFILE.salt_len)
    stored = [{"hash": _hash_recovery(code, salt), "used_at": None} for code in codes]
    return [f"{code[:5]}-{code[5:]}" for code in codes], stored


def _hash_like(code: str, stored: str) -> str:
    """The hash of a code, with the salt and settings of a stored one."""
    salt = stored.split("$")[4]
    return _hash_recovery(
        code,
        base64.b64decode(salt + "=" * (-len(salt) % 4)),
        extract_parameters(stored),
    )


def recovery_codes_left(user: dict) -> int:
    return sum(
        1
        for c in (user.get("mfa") or {}).get("recovery_codes", [])
        if c["used_at"] is None
    )


# --- using a code ----------------------------------------------------------------


def normalise(code: str) -> str:
    return re.sub(r"[\s\-]", "", code).upper()


async def _use_app_code(db, redis, user: dict, code: str) -> bool:
    user_id, mfa = str(user["_id"]), user["mfa"]
    key = f"{WRONG_CODES_PREFIX}{user_id}"
    if int(await redis.get(key) or 0) >= WRONG_CODES_LIMIT:
        raise Problem(
            "account-locked",
            "Too many wrong codes for this account. Use a recovery code, or try again in a few hours.",
            headers={"Retry-After": str(await redis.ttl(key))},
        )
    try:
        secret = decrypt(mfa["totp_secret_enc"])
    except InvalidToken as exc:
        # MFA_ENCRYPTION_KEY isn't the one this secret was stored with.
        log.error("second_factor_secret_unreadable", user_id=user_id)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Codes from your app can't be checked right now. Use a recovery code.",
        ) from exc
    step = matching_step(secret, code, after=mfa["last_step"])
    if step is not None:
        # Conditional: of two requests with the same code, one gets it.
        result = await db.users.update_one(
            {
                "_id": user["_id"],
                "mfa.totp_secret_enc": mfa["totp_secret_enc"],
                "mfa.last_step": {"$lt": step},
            },
            {"$set": {"mfa.last_step": step}},
        )
        if result.modified_count:
            return True
    await redis.set(key, 0, ex=WRONG_CODES_WINDOW, nx=True)
    if await redis.incr(key) == WRONG_CODES_LIMIT:
        await notify(user["email"], "second_factor_guessing")
    return False


async def _use_recovery_code(db, user: dict, code: str) -> bool:
    stored = user["mfa"].get("recovery_codes") or []
    if not stored or len(code) != RECOVERY_LENGTH:
        return False
    hashed = await in_hash_slot(_hash_like, code, stored[0]["hash"])
    result = await db.users.update_one(
        {
            "_id": user["_id"],
            "mfa.recovery_codes": {"$elemMatch": {"hash": hashed, "used_at": None}},
        },
        {"$set": {"mfa.recovery_codes.$.used_at": datetime.now(UTC)}},
    )
    return bool(result.modified_count)


async def use_code(db, redis, user: dict, code: str) -> str | None:
    """Use up a code from the app or a recovery code. Returns "app" or
    "recovery", or None for a wrong, expired or already used one."""
    code = normalise(code)
    if len(code) == 6 and code.isascii() and code.isdigit():
        return "app" if await _use_app_code(db, redis, user, code) else None
    return "recovery" if await _use_recovery_code(db, user, code) else None


# --- turning it on and off ----------------------------------------------------------


async def enable(
    db, redis, user: dict, secret_enc: str, step: int, replaces: str | None
) -> list[str] | None:
    """Store a confirmed app and return its new recovery codes, or None when
    the account's second factor changed since the setup started. `step` is the
    confirming code's, so that code doesn't work again."""
    codes, stored = await in_hash_slot(_new_recovery_codes)
    unchanged = {"mfa.totp_secret_enc": replaces} if replaces else {"mfa": None}
    result = await db.users.update_one(
        # Active: not deleted meanwhile, when only a minimal record is left.
        {"_id": user["_id"], "is_active": True, **unchanged},
        {
            "$set": {
                "mfa": {
                    "totp_secret_enc": secret_enc,
                    "enrolled_at": datetime.now(UTC),
                    "last_step": step,
                    "recovery_codes": stored,
                }
            }
        },
    )
    if not result.modified_count:
        return None
    await redis.delete(
        f"{WRONG_CODES_PREFIX}{user['_id']}"
    )  # those were guesses at the old secret
    return codes


async def replace_recovery_codes(db, user: dict) -> list[str] | None:
    codes, stored = await in_hash_slot(_new_recovery_codes)
    result = await db.users.update_one(
        {"_id": user["_id"], "mfa.totp_secret_enc": user["mfa"]["totp_secret_enc"]},
        {"$set": {"mfa.recovery_codes": stored}},
    )
    return codes if result.modified_count else None


async def remove(db, redis, user_id) -> bool:
    """Forget an account's second factor. False when it had none."""
    result = await db.users.update_one(
        {"_id": user_id, "mfa": {"$ne": None}}, {"$unset": {"mfa": ""}}
    )
    await redis.delete(f"{WRONG_CODES_PREFIX}{user_id}")
    return bool(result.modified_count)
