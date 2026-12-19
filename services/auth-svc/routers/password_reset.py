import asyncio
import random
import secrets
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime, timezone
import bcrypt
from db.mongodb import get_db
from db.redis import get_redis
from config import settings
from kafka.producer import publish

router = APIRouter()

OTP_PREFIX           = "pwd_otp:"
RESET_TKN_PREFIX     = "pwd_reset_tkn:"
OTP_EXPIRE_SEC       = settings.otp_expire_seconds   # 900 (15 min)
RESET_TKN_EXPIRE     = 600                            # 10 min to submit new password after OTP verified

_OTP_ATTEMPT_PREFIX  = "pwd_otp_attempts:"
_OTP_ATTEMPT_LIMIT   = 10
_OTP_ATTEMPT_WINDOW  = OTP_EXPIRE_SEC


async def _check_otp_attempts(email: str, redis) -> None:
    key = f"{_OTP_ATTEMPT_PREFIX}{email}"
    count = await redis.incr(key)
    if count == 1:
        await redis.expire(key, _OTP_ATTEMPT_WINDOW)
    if count > _OTP_ATTEMPT_LIMIT:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many attempts. Request a new code.")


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
async def forgot_password( body: ForgotPasswordRequest, db=Depends(get_db), redis=Depends(get_redis), ):
    """Send an 8-digit OTP to the user's email. Always returns 202 — never leaks registration status."""
    user = await db.users.find_one({"email": body.email, "is_active": True})
    if not user:
        return {"detail": "If that email is registered you will receive a code shortly"}

    otp = _gen_otp()
    await redis.setex(f"{OTP_PREFIX}{body.email}", OTP_EXPIRE_SEC, otp)

    await publish("email.otp", {"email": body.email, "otp": otp})

    return {"detail": "If that email is registered you will receive a code shortly"}


@router.post("/verify-otp", status_code=status.HTTP_200_OK)
async def verify_otp( body: VerifyOtpRequest, redis=Depends(get_redis), ):
    """Verify the OTP. On success returns a short-lived reset_token the client uses for /reset-password."""
    await _check_otp_attempts(body.email, redis)

    stored = await redis.get(f"{OTP_PREFIX}{body.email}")
    if not stored or stored != body.otp:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired code",
        )

    # Consume OTP and attempt counter immediately — one-time use
    await redis.delete(f"{OTP_PREFIX}{body.email}", f"{_OTP_ATTEMPT_PREFIX}{body.email}")

    reset_token = secrets.token_urlsafe(32)
    await redis.setex(f"{RESET_TKN_PREFIX}{reset_token}", RESET_TKN_EXPIRE, body.email)

    return {"reset_token": reset_token}


@router.post("/reset-password", status_code=status.HTTP_200_OK)
async def reset_password( body: ResetPasswordRequest, db=Depends(get_db), redis=Depends(get_redis), ):
    """Exchange a verified reset_token for a new password."""
    key = f"{RESET_TKN_PREFIX}{body.reset_token}"
    email = await redis.get(key)
    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )

    hashed = await asyncio.get_event_loop().run_in_executor(
        None, lambda: bcrypt.hashpw(body.new_password.encode(), bcrypt.gensalt(rounds=12)).decode()
    )
    result = await db.users.update_one(
        {"email": email, "is_active": True},
        {"$set": {"hashed_password": hashed, "updated_at": datetime.now(timezone.utc)}},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    await redis.delete(key)
    return {"detail": "Password updated successfully"}
