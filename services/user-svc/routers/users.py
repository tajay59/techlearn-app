import hashlib
import secrets
from datetime import UTC, datetime, timedelta

import structlog
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from pymongo import ReturnDocument

from config import settings
from db.mongodb import get_db
from kafka.producer import publish
from models.user import EditorPrefs, UserCreate, UserInvite, UserResponse, UserUpdate
from techlearn_common.mongo import object_id
from techlearn_common.paging import Page, Paging
from techlearn_common.problems import Problem
from techlearn_common.sessions import end_sessions
from utils.auth import get_current_user
from utils.passwords import hash_password

log = structlog.get_logger()

router = APIRouter()


def _serialize(user: dict) -> dict:
    user["id"] = str(user.pop("_id"))
    user.pop("hashed_password", None)
    user.pop("invite_token_hash", None)
    # auth-svc's data: only whether there is one leaves this service (ADR-0031)
    user["second_factor"] = bool((user.pop("mfa", None) or {}).get("totp_secret_enc"))
    user.setdefault("invite_status", "active")
    return user


@router.get("", response_model=Page[UserResponse])
async def list_users(
    paging: Paging = Depends(),
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    _, role = current_user
    log.debug("list_users_called", role=role)
    if role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    users, total = await paging.find(db.users, {}, [("_id", -1)])
    return paging.answer([_serialize(u) for u in users], total)


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    body: UserCreate,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    _, role = current_user
    if role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)

    existing = await db.users.find_one(
        {"$or": [{"email": body.email}, {"username": body.username}]}
    )

    if existing:
        raise Problem("already-exists", "Email or username already taken")

    hashed = await hash_password(body.password)
    doc = {
        "username": body.username,
        "email": body.email,
        "hashed_password": hashed,
        "full_name": body.full_name,
        "role": body.role,
        "is_active": True,
        "created_at": datetime.now(UTC),
        "last_login": None,
    }
    result = await db.users.insert_one(doc)
    doc["_id"] = result.inserted_id

    await publish(
        "user.created",
        {
            "user_id": str(result.inserted_id),
            "username": body.username,
            "role": body.role,
            "email": body.email,
        },
    )
    await publish(
        "email.user_created",
        {
            "email": body.email,
            "username": body.username,
            "full_name": body.full_name,
            "role": body.role,
        },
    )

    return _serialize(doc)


def _new_invite() -> tuple[str, dict]:
    """A random token for the e-mail, and what is stored: only its hash."""
    token = secrets.token_urlsafe(32)
    return token, {
        "invite_token_hash": hashlib.sha256(token.encode()).hexdigest(),
        "invite_expires_at": datetime.now(UTC)
        + timedelta(days=settings.invite_valid_days),
    }


@router.post(
    "/invite", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
async def invite_user(
    body: UserInvite,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    """Invite someone by e-mail. The e-mail links to /accept-invite, where they
    set a password (auth-svc routers/invite.py). Inviting an address whose
    invitation is still pending sends a new link and voids the old one."""
    _, role = current_user
    if role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    token, invite_fields = _new_invite()
    existing = await db.users.find_one({"email": body.email})
    if existing and existing.get("invite_status") != "pending":
        raise Problem("already-exists", "Email already registered", field="email")
    if existing:
        doc = await db.users.find_one_and_update(
            {"_id": existing["_id"], "invite_status": "pending"},
            {"$set": {**invite_fields, "full_name": body.full_name, "role": body.role}},
            return_document=ReturnDocument.AFTER,
        )
        if doc is None:
            raise Problem("already-exists", "Email already registered", field="email")
    else:
        username = body.email.split("@")[0]
        if await db.users.find_one({"username": username}, {"_id": 1}):
            username = f"{username}-{secrets.token_hex(2)}"  # usernames are unique
        doc = {
            "username": username,
            "email": body.email,
            "hashed_password": "",
            "full_name": body.full_name,
            "role": body.role,
            "is_active": False,
            "invite_status": "pending",
            "created_at": datetime.now(UTC),
            "last_login": None,
            **invite_fields,
        }
        result = await db.users.insert_one(doc)
        doc["_id"] = result.inserted_id
        await publish(
            "user.invited",
            {
                "user_id": str(result.inserted_id),
                "email": body.email,
                "role": body.role,
            },
        )
    await publish(
        "email.user_invited",
        {
            "email": body.email,
            "full_name": body.full_name,
            "role": body.role,
            "invite_token": token,
            "valid_days": settings.invite_valid_days,
        },
    )
    return _serialize(doc)


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    user_id, _ = current_user
    user = await db.users.find_one({"_id": ObjectId(user_id), "is_active": True})
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return _serialize(user)


@router.get("/me/editor-prefs", response_model=EditorPrefs)
async def get_editor_prefs(
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    user_id, _ = current_user
    user = await db.users.find_one({"_id": ObjectId(user_id)}, {"editor_prefs": 1})
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return user.get("editor_prefs") or EditorPrefs()


@router.put("/me/editor-prefs", response_model=EditorPrefs)
async def put_editor_prefs(
    body: EditorPrefs,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    user_id, _ = current_user
    prefs = body.model_dump()
    result = await db.users.find_one_and_update(
        {"_id": ObjectId(user_id)},
        {"$set": {"editor_prefs": prefs}},
        return_document=ReturnDocument.AFTER,
        projection={"editor_prefs": 1},
    )
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return result.get("editor_prefs") or prefs


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: str,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    caller_id, role = current_user
    if role != "admin" and caller_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    user = await db.users.find_one({"_id": object_id(user_id)})
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return _serialize(user)


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    body: UserUpdate,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    _, role = current_user
    if role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    update = {k: v for k, v in body.model_dump(exclude_none=True).items()}
    # The account as it was, to see what this change changed.
    before = await db.users.find_one_and_update(
        {"_id": object_id(user_id)},
        {"$set": update},
        return_document=ReturnDocument.BEFORE,
    )
    if not before:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    result = {**before, **update}
    # A token carries the role it was issued with, so a new role or a
    # deactivation signs the person out everywhere (ADR-0030).
    if before.get("is_active") and not result["is_active"]:
        await end_sessions(db, publish, user_id, "deactivated")
    elif result["role"] != before["role"]:
        await end_sessions(db, publish, user_id, "role_changed")
    await publish("user.updated", {"user_id": user_id, "changes": update})
    return _serialize(result)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: str,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    _, role = current_user
    if role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    deleted = await db.users.find_one_and_delete(
        {"_id": object_id(user_id)}, projection={"email": 1}
    )
    if deleted is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    # Each service removes what it holds about the person (DATA_SCHEMA 13.3).
    # notif-svc knows people by their address, which is gone from here by now.
    # Published first: publish doesn't raise and ending the sessions can, and a
    # second try would answer 404 without telling anyone. Sessions that don't
    # end here can't be refreshed without the account.
    await publish("user.deleted", {"user_id": user_id, "email": deleted.get("email")})
    await end_sessions(db, publish, user_id, "account_deleted")
