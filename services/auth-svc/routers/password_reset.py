import random
import secrets
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr, Field

from config import settings
from db.mongodb import get_db
from db.redis import get_redis
from kafka.producer import publish
from techlearn_common.emails import find_by_email, normalise
from utils.passwords import hash_password
from utils.sessions import end_all_sessions

router = APIRouter()

OTP_PREFIX = "pwd_otp:"
RESET_TKN_PREFIX = "pwd_reset_tkn:"
OTP_EXPIRE_SEC = settings.otp_expire_seconds  # 900 (15 min)
RESET_TKN_EXPIRE = 600  # 10 min to submit new password after OTP verified

_OTP_ATTEMPT_PREFIX = "pwd_otp_attempts:"
_OTP_ATTEMPT_LIMIT = 10
_OTP_ATTEMPT_WINDOW = OTP_EXPIRE_SEC


async def _check_otp_attempts(email: str, redis) -> None:
    key = f"{_OTP_ATTEMPT_PREFIX}{email}"
    count = await redis.incr(key)
    if count == 1:
        await redis.expire(key, _OTP_ATTEMPT_WINDOW)
    if count > _OTP_ATTEMPT_LIMIT:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many attempts. Request a new code.",
        )


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class VerifyOtpRequest(BaseModel):
    email: EmailStr
    otp: str


class ResetPasswordRequest(BaseModel):
    reset_token: str
    new_password: str = Field(min_length=8, max_length=72)


def _gen_otp() -> str:
    return f"{random.SystemRandom().randint(0, 99_999_999):08d}"


@router.post("/forgot-password", status_code=status.HTTP_202_ACCEPTED)
async def forgot_password(
    body: ForgotPasswordRequest,
    db=Depends(get_db),
    redis=Depends(get_redis),
):
    """Send an 8-digit OTP to the user's email. Always returns 202 — never leaks registration status."""
    user = await find_by_email(db.users, body.email, {"is_active": True})
    if not user:
        return {"detail": "If that email is registered you will receive a code shortly"}

    otp = _gen_otp()
    await redis.setex(f"{OTP_PREFIX}{normalise(body.email)}", OTP_EXPIRE_SEC, otp)

    await publish("email.otp", {"email": user["email"], "otp": otp})

    return {"detail": "If that email is registered you will receive a code shortly"}


@router.post("/verify-otp", status_code=status.HTTP_200_OK)
async def verify_otp(
    body: VerifyOtpRequest,
    redis=Depends(get_redis),
):
    """Verify the OTP. On success returns a short-lived reset_token the client uses for /reset-password."""
    address = normalise(body.email)
    await _check_otp_attempts(address, redis)

    stored = await redis.get(f"{OTP_PREFIX}{address}")
    if not stored or stored != body.otp:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired code",
        )

    # Consume OTP and attempt counter immediately — one-time use
    await redis.delete(f"{OTP_PREFIX}{address}", f"{_OTP_ATTEMPT_PREFIX}{address}")

    reset_token = secrets.token_urlsafe(32)
    await redis.setex(f"{RESET_TKN_PREFIX}{reset_token}", RESET_TKN_EXPIRE, body.email)

    return {"reset_token": reset_token}


@router.post("/reset-password", status_code=status.HTTP_200_OK)
async def reset_password(
    body: ResetPasswordRequest,
    request: Request,
    db=Depends(get_db),
    redis=Depends(get_redis),
):
    """Exchange a verified reset_token for a new password. Ends every session of
    the account: whoever knew the old password is signed out."""
    key = f"{RESET_TKN_PREFIX}{body.reset_token}"
    email = await redis.get(key)
    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )

    hashed = await hash_password(body.new_password)
    user = await find_by_email(db.users, email, {"is_active": True})
    if user:
        user = await db.users.find_one_and_update(
            {"_id": user["_id"], "is_active": True},
            {"$set": {"hashed_password": hashed, "updated_at": datetime.now(UTC)}},
            projection={"_id": 1},
        )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    # Before the reset token is used up, so a failure here can be tried again.
    await end_all_sessions(db, str(user["_id"]), "password_reset", request)
    await redis.delete(key)
    return {"detail": "Password updated successfully"}
