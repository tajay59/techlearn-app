"""Remove an account's second factor from the server (ADR-0031), for an admin
who has lost both the phone and the recovery codes when no other admin can
reset it on the Users page.

    docker compose exec auth-svc python reset_second_factor.py admin@example.com

It asks before it changes anything (--yes skips that). The person is signed out
everywhere, gets an e-mail, and as an admin or editor sets up a new second factor
at the next sign-in. The password stays as it is.
"""

import argparse
import asyncio
import sys

import structlog

from db import mongodb, redis
from kafka import producer
from techlearn_common.audit import record
from techlearn_common.emails import find_by_email
from techlearn_common.sessions import end_sessions
from utils import second_factor
from utils.account_notices import notify

log = structlog.get_logger()


async def run(email: str, assume_yes: bool) -> str | None:
    """None when it worked, otherwise what went wrong."""
    db = mongodb.get_db()
    user = await find_by_email(db.users, email)
    if not user:
        return f"No account has the e-mail address {email}."
    if not second_factor.is_enabled(user):
        return f"{email} ({user['role']}) has no second factor to remove."
    if not assume_yes:
        question = (
            f"Remove the second factor of {user['full_name']} <{email}>, role {user['role']}, "
            "and sign them out everywhere? Type yes: "
        )
        answer = await asyncio.to_thread(input, question)
        if answer.strip().lower() != "yes":
            return "Nothing changed."
    user_id = str(user["_id"])
    await second_factor.remove(db, redis.get_redis(), user["_id"])
    # exec's output isn't in the container's log; `by` says it was done here.
    log.warning("second_factor_reset", user_id=user_id, by="command line")
    await record(db, None, "user.second_factor_reset", user_id)
    await end_sessions(db, producer.publish, user_id, "second_factor_reset")
    await notify(email, "second_factor_reset")
    print(
        f"Done. {email} can sign in with the password"
        + (
            " and will be asked to set up a new second factor."
            if second_factor.is_required(user["role"])
            else "."
        )
    )
    return None


async def main() -> str | None:
    parser = argparse.ArgumentParser(description="Remove an account's second factor.")
    parser.add_argument("email")
    parser.add_argument("--yes", action="store_true", help="don't ask first")
    args = parser.parse_args()
    await mongodb.connect()
    await redis.connect()
    await producer.start()
    try:
        return await run(args.email, args.yes)
    finally:
        await producer.stop()
        await redis.disconnect()
        await mongodb.disconnect()


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
