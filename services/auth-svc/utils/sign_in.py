"""From a proven password to a session (TRD SEC-9, ADR-0031).

Every way to sign in ends here, so the rule is in one place: an account with a
second factor gets a session only after its code, and an account whose role
must have one gets a session only after setting it up.
"""

from datetime import UTC, datetime

import structlog
from fastapi import Request, Response
from redis.asyncio import Redis

from models.auth import SecondStep, TokenResponse
from techlearn_common.mongo import Database, Document
from utils import challenges, second_factor
from utils.jwt import token_response
from utils.session_cookies import set_session_cookies
from utils.sessions import client_ip, start_session

log = structlog.get_logger()


def second_step(user: Document) -> str | None:
    """What must follow the password: "code", "setup" or nothing."""
    if second_factor.is_enabled(user):
        return "code"
    return "setup" if second_factor.is_required(user["role"]) else None


async def ask_second_step(redis: Redis, user: Document, request: Request) -> SecondStep:
    """The answer to a right password when more is needed: no cookie, no token."""
    kind = second_step(user)
    token, secret = await challenges.start(redis, user, kind)
    log.info(
        "second_step_asked",
        user_id=str(user["_id"]),
        kind=kind,
        address=client_ip(request),
    )
    return step_answer(user, kind, token, secret)


def step_answer(
    user: Document, kind: str, token: str, secret: bytes | None
) -> SecondStep:
    return SecondStep(
        second_step="code" if kind == "code" else "setup",
        challenge=token,
        expires_in=challenges.lifetime(kind),
        secret=second_factor.secret_text(secret) if secret else None,
        otpauth_uri=second_factor.otpauth_uri(secret, user["email"])
        if secret
        else None,
    )


async def finish_sign_in(
    db: Database,
    user: Document,
    request: Request,
    response: Response,
    *,
    with_code: bool,
) -> TokenResponse:
    """Start the session and set its cookies."""
    if not with_code and second_step(user):
        raise RuntimeError("a sign-in that needs a second step can't finish without it")
    user_id = str(user["_id"])
    session = await start_session(db, user_id, request, second_factor=with_code)
    await db.users.update_one(
        # Not if the account was closed or deleted a moment ago
        {"_id": user["_id"], "is_active": True},
        {"$set": {"last_login": datetime.now(UTC)}},
    )
    set_session_cookies(response, session.refresh_token, session.max_age)
    return token_response(user_id, user["role"], session.session_id)
