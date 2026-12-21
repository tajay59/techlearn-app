from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status, Response, Cookie
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordRequestForm
from bson import ObjectId
from datetime import datetime, timezone
import structlog
from db.mongodb import get_db
from db.redis import get_redis
from utils.auth import get_current_user
from utils.jwt import token_response
from utils.sessions import SessionRefused, client_ip, end_all_sessions, rotate_session, sign_out, start_session
from models.auth import TokenResponse
from utils.account_notices import record_daily_failure
from utils.session_cookies import set_session_cookies, clear_session_cookies
from utils.passwords import upgrade_hash, verify_password

router = APIRouter()
log = structlog.get_logger()

_LOGIN_RATE_PREFIX    = "login_rl:"
_LOGIN_RATE_LIMIT     = 5     # max attempts per window per IP
_LOGIN_RATE_WINDOW    = 60    # seconds

# The lockout counts failures per account *and* address (Security model SC-2):
# someone who knows an address can lock it only for their own address, not for
# its owner.
_LOCKOUT_PREFIX       = "login_fail:"
_LOCKOUT_THRESHOLD    = 10    # failed attempts before lockout
_LOCKOUT_WINDOW       = 900   # 15 minutes


async def _check_login_rate(ip: str, redis) -> None:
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


def _lockout_key(user_id: str, ip: str) -> str:
    return f"{_LOCKOUT_PREFIX}{user_id}:{ip}"


async def _check_lockout(user_id: str, redis, ip: str) -> None:
    key = _lockout_key(user_id, ip)
    count = await redis.get(key)
    if count and int(count) >= _LOCKOUT_THRESHOLD:
        ttl = await redis.ttl(key)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Account locked due to too many failed attempts. Try again in {ttl}s.",
            headers={"Retry-After": str(ttl)},
        )


async def _record_failure(user_id: str, redis, ip: str, email: str) -> None:
    key = _lockout_key(user_id, ip)
    pipe = redis.pipeline()
    pipe.incr(key)
    pipe.expire(key, _LOCKOUT_WINDOW)
    await pipe.execute()
    # From every address together: at the daily ceiling the owner is
    # e-mailed, and the account isn't locked (SC-2).
    await record_daily_failure(user_id, email, redis)


async def _clear_failures(user_id: str, redis, ip: str) -> None:
    await redis.delete(_lockout_key(user_id, ip))


@router.post("/login", response_model=TokenResponse)
async def login(
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    form: OAuth2PasswordRequestForm = Depends(),
    db=Depends(get_db),
    redis=Depends(get_redis),
):
    # Defence-in-depth: 5 attempts/min/IP (Kong already blocks at 10/min/IP)
    await _check_login_rate(client_ip(request), redis)

    user = await db.users.find_one({"email": form.username, "is_active": True})

    # Check lockout before the hash only when the user exists — a 429 on a known account
    # is acceptable; it does not reveal existence to someone who didn't register.
    if user:
        user_id = str(user["_id"])
        await _check_lockout(user_id, redis, client_ip(request))

    # Always check a hash, to equalise response time for unknown vs wrong-password paths.
    # An account without a password (an invitation not yet accepted, then
    # activated by hand) fails like a wrong password, not with a 500 (TAD RISK-24).
    stored_hash = (user or {}).get("hashed_password") or ""
    pw_ok, needs_rehash = await verify_password(form.password, stored_hash)

    if not user or not pw_ok:
        if user:
            await _record_failure(user_id, redis, client_ip(request), user["email"])
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    await _clear_failures(user_id, redis, client_ip(request))
    session = await start_session(db, user_id, request)

    # Fire-and-forget — last_login update is not load-bearing for the response
    background_tasks.add_task(
        db.users.update_one,
        {"_id": user["_id"]},
        {"$set": {"last_login": datetime.now(timezone.utc)}},
    )
    # A bcrypt hash (or one with older settings) becomes Argon2id now that the
    # password is known; after the response, and never failing the sign-in.
    if needs_rehash:
        background_tasks.add_task(upgrade_hash, db.users, user["_id"], stored_hash, form.password, log)

    set_session_cookies(response, session.refresh_token, session.max_age)
    return token_response(user_id, user["role"], session.session_id)


def _session_over(detail: str) -> JSONResponse:
    """401, and the cookies go: the next visit doesn't ask for a session that
    can't come back."""
    response = JSONResponse({"detail": detail}, status_code=status.HTTP_401_UNAUTHORIZED)
    clear_session_cookies(response)
    return response


@router.post("/refresh", response_model=TokenResponse)
async def refresh(request: Request, response: Response, refresh_token: str = Cookie(default=None), db=Depends(get_db)):
    if not refresh_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="No refresh token")
    try:
        session = await rotate_session(db, refresh_token, request)
    except SessionRefused as exc:
        return _session_over(str(exc))

    # The role comes from the account, never from the old token.
    user = await db.users.find_one({"_id": ObjectId(session.user_id), "is_active": True})
    if not user:
        await end_all_sessions(db, session.user_id, "account_inactive", request)
        return _session_over("User not found")

    set_session_cookies(response, session.refresh_token, session.max_age)
    return token_response(session.user_id, user["role"], session.session_id)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(request: Request, response: Response, refresh_token: str = Cookie(default=None), db=Depends(get_db)):
    await sign_out(db, refresh_token, request)
    clear_session_cookies(response)


@router.post("/logout-all", status_code=status.HTTP_204_NO_CONTENT)
async def logout_all(
    request: Request, response: Response,
    current_user: tuple = Depends(get_current_user), db=Depends(get_db),
):
    """Sign out everywhere: ends all of the caller's sessions, this one too."""
    user_id, _ = current_user
    await end_all_sessions(db, user_id, "signed_out_everywhere", request)
    clear_session_cookies(response)


@router.get("/me")
async def me(current_user: tuple = Depends(get_current_user), db=Depends(get_db)):
    user_id, _ = current_user
    user = await db.users.find_one({"_id": ObjectId(user_id), "is_active": True})
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return {
        "id":         str(user["_id"]),
        "username":   user["username"],
        "email":      user["email"],
        "full_name":  user["full_name"],
        "role":       user["role"],
        "is_active":  user["is_active"],
        "created_at": user["created_at"],
        "last_login": user.get("last_login"),
    }
