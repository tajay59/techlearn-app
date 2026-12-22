"""E-mails to an account's owner that they didn't ask for, sent by notif-svc
from the topic ``email.account_notice``. The payload is ``{email, kind}``:

- ``account_exists``: someone signed up with this address, which already has
  an account (Security model SD-11). The sign-up answer is the same as for a
  new address; the owner gets links to sign in and to reset the password.
- ``failed_sign_ins``: the account has had ``DAILY_FAILURE_CEILING`` failed
  sign-ins in a day, from any addresses (SC-2). It isn't locked for that: the
  owner is told, with a link to change the password.
- ``second_factor_on``, ``second_factor_off``, ``second_factor_reset`` (by an
  admin, or on the server), ``recovery_code_used``, ``recovery_codes_new``:
  what happened to the account's second factor (ADR-0031). Mostly the owner's
  own doing; they must hear of it when it wasn't.
- ``second_factor_guessing``: someone who has the password has sent many wrong
  codes.

The payload never holds a code or a secret.
"""

from kafka.producer import publish

ACCOUNT_NOTICE_TOPIC = "email.account_notice"

# At most one sign-up note per address in this many seconds, so the sign-up
# form can't be used to fill someone's inbox.
NOTICE_INTERVAL = 900
_NOTICE_PREFIX = "reg_exists_notice:"

DAILY_FAILURE_CEILING = 100
DAY = 24 * 60 * 60
_DAILY_PREFIX = "login_fail_day:"


async def notify(email: str, kind: str) -> None:
    await publish(ACCOUNT_NOTICE_TOPIC, {"email": email, "kind": kind})


async def notify_existing_account(email: str, redis) -> bool:
    """Ask notif-svc to e-mail the owner; False when a note went out recently."""
    if not await redis.set(
        f"{_NOTICE_PREFIX}{email}", "1", ex=NOTICE_INTERVAL, nx=True
    ):
        return False
    await notify(email, "account_exists")
    return True


async def record_daily_failure(user_id: str, email: str, redis) -> int:
    """Count a failed sign-in towards the account's daily total, from any
    address; at the ceiling, e-mail the owner once. Returns the count."""
    key = f"{_DAILY_PREFIX}{user_id}"
    count = await redis.incr(key)
    if count == 1:
        await redis.expire(key, DAY)
    if count == DAILY_FAILURE_CEILING:
        await notify(email, "failed_sign_ins")
    return count
