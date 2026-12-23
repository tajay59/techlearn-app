"""The sign-in lockout (TRD SEC-2), shared by the password step, the second
step and the settings that ask for the password again.

It counts failures per account *and* address (Security model SC-2): someone
who knows an e-mail address can lock it only for their own network address,
not for its owner.
"""

from fastapi import HTTPException, status
from redis.asyncio import Redis

from utils.account_notices import record_daily_failure

LOCKOUT_PREFIX = "login_fail:"
LOCKOUT_THRESHOLD = 10  # failed attempts before lockout
LOCKOUT_WINDOW = 900  # 15 minutes


def _key(user_id: str, ip: str) -> str:
    return f"{LOCKOUT_PREFIX}{user_id}:{ip}"


async def check_lockout(user_id: str, redis: Redis, ip: str) -> None:
    key = _key(user_id, ip)
    count = await redis.get(key)
    if count and int(count) >= LOCKOUT_THRESHOLD:
        ttl = await redis.ttl(key)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Account locked due to too many failed attempts. Try again in {ttl}s.",
            headers={"Retry-After": str(ttl)},
        )


async def count_failure(user_id: str, redis: Redis, ip: str) -> None:
    """A wrong password or a wrong code: both count towards the lockout."""
    key = _key(user_id, ip)
    pipe = redis.pipeline()
    pipe.incr(key)
    pipe.expire(key, LOCKOUT_WINDOW)
    await pipe.execute()


async def record_wrong_password(
    user_id: str, redis: Redis, ip: str, email: str
) -> None:
    await count_failure(user_id, redis, ip)
    # From every address together: at the daily ceiling the owner is
    # e-mailed, and the account isn't locked (SC-2).
    await record_daily_failure(user_id, email, redis)


async def clear_failures(user_id: str, redis: Redis, ip: str) -> None:
    await redis.delete(_key(user_id, ip))
