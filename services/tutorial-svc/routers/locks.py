# pyright: strict
import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from redis.asyncio import Redis

from db.mongodb import get_db
from db.redis import get_redis
from techlearn_common.audit import record
from techlearn_common.mongo import Database
from utils.access import get_editable_tutorial, oid, tutorial_locked
from utils.auth import get_current_user

router = APIRouter()

LOCK_PREFIX = "lock:tutorial:"
LOCK_TTL = (
    600  # 10 minutes — heartbeat fires every 5 min, giving 2 full cycles before expiry
)


def _lock_keys(redis: Redis) -> AsyncIterator[str]:
    # redis-py gives scan_iter's result no type; it is text (db/redis.py decodes).
    return redis.scan_iter(f"{LOCK_PREFIX}*")  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]


@router.get("/{tutorial_id}/lock")
async def check_lock(
    tutorial_id: str,
    current_user: tuple[str, str] = Depends(get_current_user),
    redis: Redis = Depends(get_redis),
):
    oid(tutorial_id)
    raw = await redis.get(f"{LOCK_PREFIX}{tutorial_id}")
    if not raw:
        return {"locked": False}
    lock = json.loads(raw)
    return {"locked": True, "locked_by": lock["locked_by_name"], "since": lock["since"]}


@router.post("/{tutorial_id}/lock/acquire")
async def acquire_lock(
    tutorial_id: str,
    current_user: tuple[str, str] = Depends(get_current_user),
    redis: Redis = Depends(get_redis),
    db: Database = Depends(get_db),
):
    user_id, role = current_user
    # Only the author, an editor or an admin may take the lock (TAD RISK-3).
    await get_editable_tutorial(db, tutorial_id, user_id, role)
    user = (
        await db.users.find_one(
            {"_id": ObjectId(user_id)}, {"full_name": 1, "username": 1}
        )
        if ObjectId.is_valid(user_id)
        else None
    )
    display_name = (
        (user or {}).get("full_name") or (user or {}).get("username") or user_id
    )
    lock_data = json.dumps(
        {
            "locked_by_id": user_id,
            "locked_by_name": display_name,
            "since": datetime.now(UTC).isoformat(),
        }
    )
    key = f"{LOCK_PREFIX}{tutorial_id}"
    while not await redis.set(key, lock_data, nx=True, ex=LOCK_TTL):
        raw = await redis.get(key)
        if not raw:
            continue  # released or expired since the line above: it is free now
        lock = json.loads(raw)
        holder = lock.get("locked_by_name") or lock.get("locked_by") or "another user"
        raise tutorial_locked(holder, lock.get("locked_by_id"), lock.get("since"))
    return {"locked": True}


@router.put("/{tutorial_id}/lock/heartbeat")
async def heartbeat(
    tutorial_id: str,
    current_user: tuple[str, str] = Depends(get_current_user),
    redis: Redis = Depends(get_redis),
):
    user_id, _ = current_user
    raw = await redis.get(f"{LOCK_PREFIX}{tutorial_id}")
    if not raw:
        raise HTTPException(status_code=404, detail="Lock not found")
    lock = json.loads(raw)
    if lock.get("locked_by_id") != user_id:
        raise HTTPException(status_code=403, detail="You do not hold this lock")
    await redis.expire(f"{LOCK_PREFIX}{tutorial_id}", LOCK_TTL)
    return {"extended": True}


@router.delete("/{tutorial_id}/lock/release", status_code=204)
async def release_lock(
    tutorial_id: str,
    current_user: tuple[str, str] = Depends(get_current_user),
    redis: Redis = Depends(get_redis),
):
    user_id, _ = current_user
    raw = await redis.get(f"{LOCK_PREFIX}{tutorial_id}")
    if not raw:
        return
    lock = json.loads(raw)
    if lock.get("locked_by_id") != user_id:
        raise HTTPException(status_code=403, detail="You do not hold this lock")
    await redis.delete(f"{LOCK_PREFIX}{tutorial_id}")


async def release_locks_of(redis: Redis, user_id: str) -> None:
    """For a deleted account: a lock holds the person's name, and would keep
    others out until it expires."""
    async for key in _lock_keys(redis):
        raw = await redis.get(key)
        if raw and json.loads(raw).get("locked_by_id") == user_id:
            await redis.delete(key)


@router.delete("/admin/locks/{tutorial_id}", status_code=204)
async def force_release_lock(
    tutorial_id: str,
    current_user: tuple[str, str] = Depends(get_current_user),
    redis: Redis = Depends(get_redis),
    db: Database = Depends(get_db),
):
    _, role = current_user
    if role != "admin":
        raise HTTPException(status_code=403)
    if not await redis.delete(f"{LOCK_PREFIX}{tutorial_id}"):
        return  # it had ended already: nothing was done
    tutorial = await db.tutorials.find_one({"_id": oid(tutorial_id)}, {"title": 1})
    await record(
        db,
        current_user,
        "lock.force_release",
        tutorial_id,
        name=(tutorial or {}).get("title") or "",
    )


@router.get("/admin/locks")
async def list_locks(
    current_user: tuple[str, str] = Depends(get_current_user),
    redis: Redis = Depends(get_redis),
):
    _, role = current_user
    if role != "admin":
        raise HTTPException(status_code=403)
    locks: list[dict[str, Any]] = []
    async for key in _lock_keys(redis):
        raw = await redis.get(key)
        if raw:
            lock = json.loads(raw)
            lock["tutorial_id"] = key.replace(LOCK_PREFIX, "")
            locks.append(lock)
    return locks
