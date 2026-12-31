# pyright: strict
import structlog
from bson import ObjectId
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Cookie,
    Depends,
    HTTPException,
    Request,
    Response,
    status,
)
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordRequestForm
from redis.asyncio import Redis

from db.mongodb import get_db
from db.redis import get_redis
from models.auth import SecondStep, TokenResponse
from techlearn_common.auth import account_role
from techlearn_common.emails import find_by_email
from techlearn_common.mongo import Database
from utils import second_factor
from utils.auth import get_current_user
from utils.jwt import token_response
from utils.lockout import check_lockout, clear_failures, record_wrong_password
from utils.passwords import upgrade_hash, verify_password
from utils.session_cookies import clear_session_cookies, set_session_cookies
from utils.sessions import (
    SessionRefused,
    client_ip,
    end_all_sessions,
    end_session,
    rotate_session,
    sign_out,
)
from utils.sign_in import ask_second_step, finish_sign_in, second_step

router = APIRouter()
log = structlog.get_logger()

_LOGIN_RATE_PREFIX = "login_rl:"
_LOGIN_RATE_LIMIT = 5  # max attempts per window per IP
_LOGIN_RATE_WINDOW = 60  # seconds


async def _check_login_rate(ip: str, redis: Redis) -> None:
    key = f"{_LOGIN_RATE_PREFIX}{ip}"
    count = await redis.incr(key)
    if count == 1:
        await redis.expire(key, _LOGIN_RATE_WINDOW)
    if count > _LOGIN_RATE_LIMIT:
        ttl = await redis.ttl(key)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many login attempts. Try again in {ttl}s.",
            headers={"Retry-After": str(ttl)},
        )


@router.post("/login", response_model=TokenResponse | SecondStep)
async def login(
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    form: OAuth2PasswordRequestForm = Depends(),
    db: Database = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    # Defence-in-depth: 5 attempts/min/IP (Kong already blocks at 10/min/IP)
    await _check_login_rate(client_ip(request), redis)

    user = await find_by_email(db.users, form.username, {"is_active": True})

    # Check lockout before the hash only when the user exists — a 429 on a known account
    # is acceptable; it does not reveal existence to someone who didn't register.
    user_id = str(user["_id"]) if user else ""
    if user:
        await check_lockout(user_id, redis, client_ip(request))

    # Always check a hash, to equalise response time for unknown vs wrong-password paths.
    # An account without a password (an invitation not yet accepted, then
    # activated by hand) fails like a wrong password, not with a 500 (TAD RISK-24).
    stored_hash = (user or {}).get("hashed_password") or ""
    pw_ok, needs_rehash = await verify_password(form.password, stored_hash)

    if not user or not pw_ok:
        if user:
            await record_wrong_password(
                user_id, redis, client_ip(request), user["email"]
            )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials"
        )

    if second_step(user):
        # The challenge is tied to the stored password, so a hash that is due
        # for renewal is renewed before it, not after the answer.
        if needs_rehash:
            await upgrade_hash(db.users, user["_id"], stored_hash, form.password, log)
            user = await db.users.find_one({"_id": user["_id"]}) or user
        # The failures stay counted until the second step succeeds: a known
        # password must not buy more guesses at the code.
        return await ask_second_step(redis, user, request)

    await clear_failures(user_id, redis, client_ip(request))
    answer = await finish_sign_in(db, user, request, response, with_code=False)

    # A bcrypt hash (or one with older settings) becomes Argon2id now that the
    # password is known; after the response, and never failing the sign-in.
    if needs_rehash:
        background_tasks.add_task(
            upgrade_hash, db.users, user["_id"], stored_hash, form.password, log
        )

    return answer


def _session_over(detail: str) -> JSONResponse:
    """401, and the cookies go: the next visit doesn't ask for a session that
    can't come back."""
    response = JSONResponse(
        {"detail": detail}, status_code=status.HTTP_401_UNAUTHORIZED
    )
    clear_session_cookies(response)
    return response


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    request: Request,
    response: Response,
    refresh_token: str = Cookie(default=None),
    db: Database = Depends(get_db),
):
    if not refresh_token:
        return _session_over("No refresh token")
    try:
        session = await rotate_session(db, refresh_token, request)
    except SessionRefused as exc:
        return _session_over(str(exc))

    # The role comes from the account, never from the old token.
    user = await db.users.find_one(
        {"_id": ObjectId(session.user_id), "is_active": True}
    )
    if not user:
        await end_all_sessions(db, session.user_id, "account_inactive", request)
        return _session_over("User not found")

    # A role that must have a second factor is never given to a session without
    # one, such as one from before the rule (ADR-0031).
    if second_factor.is_required(user["role"]) and not session.second_factor:
        await end_session(
            db, session.user_id, session.session_id, "second_factor_required", request
        )
        return _session_over("Sign in again with your second factor")

    set_session_cookies(response, session.refresh_token, session.max_age)
    return token_response(session.user_id, user["role"], session.session_id)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    response: Response,
    refresh_token: str = Cookie(default=None),
    db: Database = Depends(get_db),
):
    await sign_out(db, refresh_token, request)
    clear_session_cookies(response)


@router.post("/logout-all", status_code=status.HTTP_204_NO_CONTENT)
async def logout_all(
    request: Request,
    response: Response,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    """Sign out everywhere: ends all of the caller's sessions, this one too."""
    user_id, _ = current_user
    await end_all_sessions(db, user_id, "signed_out_everywhere", request)
    clear_session_cookies(response)


@router.get("/me")
async def me(
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_id, _ = current_user
    user = await db.users.find_one({"_id": ObjectId(user_id), "is_active": True})
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return {
        "id": str(user["_id"]),
        "username": user["username"],
        "email": user["email"],
        "full_name": user["full_name"],
        "role": account_role(user["role"]),
        "is_active": user["is_active"],
        "created_at": user["created_at"],
        "last_login": user.get("last_login"),
    }
