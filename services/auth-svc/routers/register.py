import asyncio
import random
import json
import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime, timezone
import bcrypt
from db.mongodb import get_db
from db.redis import get_redis
from utils.session_cookies import set_session_cookies
from kafka.producer import publish
from utils.jwt import create_access_token, create_refresh_token
from fastapi import Response
from utils.account_notices import notify_existing_account

log = structlog.get_logger()

router = APIRouter()

REG_PENDING_PREFIX    = "reg_pending:"
REG_OTP_PREFIX        = "reg_otp:"
REG_EXPIRE_SEC        = 300   # 5 minutes

_OTP_ATTEMPT_PREFIX   = "reg_otp_attempts:"
_OTP_ATTEMPT_LIMIT    = 10
_OTP_ATTEMPT_WINDOW   = REG_EXPIRE_SEC


async def _check_otp_attempts(email: str, redis) -> None:
    key = f"{_OTP_ATTEMPT_PREFIX}{email}"
    count = await redis.incr(key)
    if count == 1:
        await redis.expire(key, _OTP_ATTEMPT_WINDOW)
    if count > _OTP_ATTEMPT_LIMIT:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many attempts. Request a new code.")


class PreRegisterRequest(BaseModel):
    username: str = Field(min_length=2, max_length=50, pattern=r"^[a-zA-Z0-9_\-]+$")
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    # The person says they are 16 or older (Security model SD-12); no date of
    # birth is asked or stored. Younger learners join by invitation.
    age_confirmed: bool = False


class VerifyRegisterRequest(BaseModel):
    email: EmailStr
    otp: str


def _gen_otp() -> str:
    return f"{random.SystemRandom().randint(0, 99_999_999):08d}"


@router.post("/pre", status_code=status.HTTP_202_ACCEPTED)
async def pre_register( body: PreRegisterRequest, db=Depends(get_db), redis=Depends(get_redis), ):
    """Validate, store the pending registration, send the code.

    The answer doesn't say whether the address already has an account (Security
    model SD-11): for one that does, nothing is stored, the owner is e-mailed a
    note instead of a code, and the answer is the same. A taken username is
    still reported.
    """
    if not body.age_confirmed:
        raise HTTPException(
            status_code=422,
            detail="You must be 16 or older to create an account",
        )
    platform = await db.platform_settings.find_one({}, {"open_registration": 1})
    if platform and platform.get("open_registration") is False:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Registration is currently closed")

    if await db.users.find_one({"username": body.username}, {"_id": 1}):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already taken")
    registered = await db.users.find_one({"email": body.email}, {"_id": 1}) is not None

    # Check for an already-pending registration — return remaining TTL so
    # the frontend can display the correct countdown on re-send.
    otp_key     = f"{REG_OTP_PREFIX}{body.email}"
    pending_key = f"{REG_PENDING_PREFIX}{body.email}"

    existing_ttl = await redis.ttl(otp_key)
    if existing_ttl and existing_ttl > 0:
        # Re-send: refresh BOTH keys so TTLs stay aligned
        otp = _gen_otp()
        hashed = await asyncio.get_event_loop().run_in_executor(
            None, lambda: bcrypt.hashpw(body.password.encode(), bcrypt.gensalt(rounds=12)).decode()
        )
        pending = json.dumps({"username": body.username, "email": body.email, "hashed_password": hashed})
        pipe = redis.pipeline()
        pipe.setex(pending_key, REG_EXPIRE_SEC, pending)
        pipe.setex(otp_key, REG_EXPIRE_SEC, otp)
        await pipe.execute()
        await publish("email.otp", {"email": body.email, "otp": otp, "type": "registration"})
        return {"detail": "emailSent", "ttl": REG_EXPIRE_SEC}

    hashed = await asyncio.get_event_loop().run_in_executor(
        None, lambda: bcrypt.hashpw(body.password.encode(), bcrypt.gensalt(rounds=12)).decode()
    )
    pending = json.dumps({
        "username":        body.username,
        "email":           body.email,
        "hashed_password": hashed,
    })

    # Hashed like a new address above, so both take as long.
    if registered:
        await notify_existing_account(body.email, redis)
        return {"detail": "emailSent", "ttl": REG_EXPIRE_SEC}
    await redis.setex(pending_key, REG_EXPIRE_SEC, pending)

    otp = _gen_otp()
    await redis.setex(otp_key, REG_EXPIRE_SEC, otp)
    await publish("email.otp", {"email": body.email, "otp": otp, "type": "registration"})

    return {"detail": "emailSent", "ttl": REG_EXPIRE_SEC}


@router.post("/verify", status_code=status.HTTP_201_CREATED)
async def verify_register( body: VerifyRegisterRequest, response: Response, db=Depends(get_db), redis=Depends(get_redis)):
    """Verify OTP, create the account, return access token."""
    otp_key     = f"{REG_OTP_PREFIX}{body.email}"
    pending_key = f"{REG_PENDING_PREFIX}{body.email}"

    await _check_otp_attempts(body.email, redis)

    stored_otp = await redis.get(otp_key)
    log.debug("otp_verify_attempt", email=body.email, otp_key=otp_key)
    if not stored_otp or stored_otp != body.otp:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired code",
        )

    pending_raw = await redis.get(pending_key)
    log.debug("otp_pending_lookup", pending_key=pending_key, found=pending_raw is not None)  # gitleaks:allow (log field name, not a secret)
    if not pending_raw:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Registration session expired — please start again",
        )

    pending = json.loads(pending_raw)

    # Double-check uniqueness in case of a race
    existing = await db.users.find_one(
        {"$or": [{"email": pending["email"]}, {"username": pending["username"]}]}
    )
    if existing:
        await redis.delete(otp_key, pending_key)
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email or username already taken")

    doc = {
        "username":        pending["username"],
        "email":           pending["email"],
        "hashed_password": pending["hashed_password"],
        "full_name":       pending["username"],
        "role":            "student",
        "is_active":       True,
        "created_at":      datetime.now(timezone.utc),
        "last_login":      None,
        # Confirmed at sign-up, which refuses anyone who doesn't (SD-12).
        "age_confirmed_at": datetime.now(timezone.utc),
    }
    result = await db.users.insert_one(doc)
    user_id = str(result.inserted_id)

    await redis.delete(otp_key, pending_key, f"{_OTP_ATTEMPT_PREFIX}{body.email}")

    await publish("user.created", {
        "user_id":  user_id,
        "username": pending["username"],
        "role":     "student",
        "email":    pending["email"],
    })

    access_token  = create_access_token({"sub": user_id, "role": "student"})
    refresh_token = create_refresh_token({"sub": user_id})

    set_session_cookies(response, refresh_token)

    return {"access_token": access_token, "token_type": "bearer"}
