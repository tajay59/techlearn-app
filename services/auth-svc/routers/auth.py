import time
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status, Response, Cookie, Header
from fastapi.security import OAuth2PasswordRequestForm
from bson import ObjectId
from datetime import datetime, timezone
import structlog
from db.mongodb import get_db
from db.redis import get_redis
from utils.jwt import create_access_token, create_refresh_token, decode_token
from models.auth import TokenResponse
from utils.account_notices import record_daily_failure
from config import settings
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


def _client_ip(request: Request) -> str:
    # X-Real-IP is set by Kong/Nginx and cannot be spoofed by the client.
    # Never use X-Forwarded-For first hop — it is client-controlled.
    return request.headers.get("X-Real-IP") or request.client.host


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
    await _check_login_rate(_client_ip(request), redis)

    user = await db.users.find_one({"email": form.username, "is_active": True})

    # Check lockout before the hash only when the user exists — a 429 on a known account
    # is acceptable; it does not reveal existence to someone who didn't register.
    if user:
        user_id = str(user["_id"])
        await _check_lockout(user_id, redis, _client_ip(request))

    # Always check a hash, to equalise response time for unknown vs wrong-password paths.
    # An account without a password (an invitation not yet accepted, then
    # activated by hand) fails like a wrong password, not with a 500 (TAD RISK-24).
    stored_hash = (user or {}).get("hashed_password") or ""
    pw_ok, needs_rehash = await verify_password(form.password, stored_hash)

    if not user or not pw_ok:
        if user:
            await _record_failure(user_id, redis, _client_ip(request), user["email"])
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    await _clear_failures(user_id, redis, _client_ip(request))
    access_token  = create_access_token({"sub": user_id, "role": user["role"]})
    refresh_token = create_refresh_token({"sub": user_id})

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

    set_session_cookies(response, refresh_token)

    return TokenResponse(access_token=access_token, token_type="bearer")


# Two tabs, or a page and its own retry, can send the same refresh token at
# once. The first replaces it; for this many seconds the others are given that
# replacement instead of being refused, unless it has been signed out since.
ROTATION_GRACE_SECONDS = 30


async def _successor(refresh_token: str, redis) -> str | None:
    successor = await redis.get(f"rotated:{refresh_token}")
    if not successor or await redis.get(f"blocklist:{successor}"):
        return None
    return successor


@router.post("/refresh", response_model=TokenResponse)
async def refresh( response: Response, refresh_token: str = Cookie(default=None), db=Depends(get_db), redis=Depends(get_redis), ):
    if not refresh_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="No refresh token")

    blocked = await redis.get(f"blocklist:{refresh_token}")
    if blocked:
        successor = await _successor(refresh_token, redis)
        if not successor:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token revoked")
        payload = decode_token(successor)
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")
        user = await db.users.find_one({"_id": ObjectId(payload["sub"]), "is_active": True})
        if not user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
        set_session_cookies(response, successor)
        return TokenResponse(
            access_token=create_access_token({"sub": str(user["_id"]), "role": user["role"]}),
            token_type="bearer",
        )

    payload = decode_token(refresh_token)
    if payload.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")

    user = await db.users.find_one({"_id": ObjectId(payload["sub"]), "is_active": True})
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    user_id = str(user["_id"])
    access_token      = create_access_token({"sub": user_id, "role": user["role"]})
    new_refresh_token = create_refresh_token({"sub": user_id})

    # Rotate: blocklist old refresh token for its remaining lifetime only
    remaining_ttl = max(1, int(payload["exp"] - time.time()))
    await redis.setex(f"rotated:{refresh_token}", ROTATION_GRACE_SECONDS, new_refresh_token)
    await redis.setex(f"blocklist:{refresh_token}", remaining_ttl, "1")
    set_session_cookies(response, new_refresh_token)
    return TokenResponse(access_token=access_token, token_type="bearer")


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout( response: Response, refresh_token: str = Cookie(default=None), redis=Depends(get_redis), ):
    # Sign out the token and any replacement it was given in the last few
    # seconds: a tab that signs out with a just-replaced token must not leave
    # its replacement usable.
    token, hops = refresh_token, 0
    while token and hops < 5:
        await redis.setex(
            f"blocklist:{token}",
            settings.refresh_token_expire_days * 86400,
            "1",
        )
        token, hops = await redis.get(f"rotated:{token}"), hops + 1
    clear_session_cookies(response)


@router.get("/me")
async def me( authorization: str = Header(default=None), db=Depends(get_db), ):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing token")
    payload = decode_token(authorization.split(" ", 1)[1])
    if payload.get("type") != "access":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")
    user = await db.users.find_one({"_id": ObjectId(payload["sub"]), "is_active": True})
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
