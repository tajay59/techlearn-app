"""Accepting an invitation (PRD ACC-8, TAD RISK-24).

user-svc creates an invited account inactive and without a password, and keeps
only the SHA-256 of a random token; the invitation e-mail links to
/accept-invite?token=... Here the invited person checks the link and sets a
password, which activates the account and signs them in; an admin or editor
sets up the second factor first (ADR-0031).

Both routes are POST, so the token never sits in a URL that a server logs, and
Kong limits them to 10 a minute per IP.
"""

import hashlib
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field
from pymongo import ReturnDocument

from db.mongodb import get_db
from db.redis import get_redis
from models.auth import SecondStep, TokenResponse
from utils.passwords import hash_password
from utils.sign_in import ask_second_step, finish_sign_in, second_step

router = APIRouter()

_INVALID = "This invitation link is invalid or has expired. Ask an administrator to send a new one."


class InviteCheck(BaseModel):
    token: str = Field(min_length=20, max_length=200)


class InviteAccept(InviteCheck):
    password: str = Field(min_length=8, max_length=72)
    full_name: str | None = Field(default=None, max_length=120)


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


async def _find_invite(db, token: str) -> dict:
    user = await db.users.find_one(
        {"invite_token_hash": _hash(token), "invite_status": "pending"}
    )
    expires = (user or {}).get("invite_expires_at")
    if expires is not None and expires.tzinfo is None:
        expires = expires.replace(tzinfo=UTC)
    if not user or expires is None or expires < datetime.now(UTC):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=_INVALID)
    return user


@router.post("/check")
async def check_invite(body: InviteCheck, db=Depends(get_db)):
    user = await _find_invite(db, body.token)
    return {
        "email": user["email"],
        "full_name": user.get("full_name") or "",
        "role": user["role"],
    }


@router.post("/accept", response_model=TokenResponse | SecondStep)
async def accept_invite(
    body: InviteAccept,
    request: Request,
    response: Response,
    db=Depends(get_db),
    redis=Depends(get_redis),
):
    user = await _find_invite(db, body.token)
    hashed = await hash_password(body.password)
    now = datetime.now(UTC)
    update: dict = {
        "$set": {
            "hashed_password": hashed,
            "is_active": True,
            "invite_status": "active",
            "activated_at": now,
        },
        "$unset": {"invite_token_hash": "", "invite_expires_at": ""},
    }
    if body.full_name and body.full_name.strip():
        update["$set"]["full_name"] = body.full_name.strip()
    # Conditional on the token still being there: a link works only once.
    activated = await db.users.find_one_and_update(
        {
            "_id": user["_id"],
            "invite_status": "pending",
            "invite_token_hash": _hash(body.token),
        },
        update,
        return_document=ReturnDocument.AFTER,
    )
    if not activated:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=_INVALID)

    # An invited admin or editor sets up the second factor before the first session.
    if second_step(activated):
        return await ask_second_step(redis, activated, request)
    return await finish_sign_in(db, activated, request, response, with_code=False)
