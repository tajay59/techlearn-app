import json
import secrets

from fastapi import APIRouter, Depends, HTTPException, Query

from db.mongodb import get_db
from db.redis import get_redis
from techlearn_common.mongo import either_form
from techlearn_common.paging import Paging
from utils.access import oid
from utils.auth import get_current_claims, get_current_user

WS_TICKET_PREFIX = "ws_ticket:"
WS_TICKET_TTL = 30  # seconds

router = APIRouter()


def _ser(doc: dict) -> dict:
    doc["id"] = str(doc.pop("_id"))
    for field in ("user_id", "tutorial_id"):
        if doc.get(field) is not None:
            doc[field] = str(doc[field])
    return doc


@router.get("")
async def list_notifications(
    paging: Paging = Depends(),
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    user_id, _ = current_user
    docs, total = await paging.find(
        db.notifications,
        {"user_id": either_form(user_id)},
        [("created_at", -1), ("_id", -1)],
    )
    return paging.answer([_ser(d) for d in docs], total)


@router.put("/{notification_id}/read")
async def mark_read(
    notification_id: str,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    user_id, _ = current_user
    await db.notifications.update_one(
        {"_id": oid(notification_id), "user_id": either_form(user_id)},
        {"$set": {"read": True}},
    )
    return {"ok": True}


@router.put("/read-all")
async def mark_all_read(
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    user_id, _ = current_user
    await db.notifications.update_many(
        {"user_id": either_form(user_id), "read": False},
        {"$set": {"read": True}},
    )
    return {"ok": True}


@router.get("/admin/audit")
async def admin_audit_log(
    event: str = Query(default=None),
    paging: Paging = Depends(),
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    _, role = current_user
    if role != "admin":
        raise HTTPException(status_code=403)
    query: dict = {}
    if event:
        query["event"] = event
    docs, total = await paging.find(db.notifications, query, [("_id", -1)])
    return paging.answer([_ser(d) for d in docs], total)


@router.post("/ws-ticket")
async def create_ws_ticket(
    claims: dict = Depends(get_current_claims),
    redis=Depends(get_redis),
):
    """A single-use, 30-second ticket for opening /ws/notifications, or /ws/mqtt
    with an author's, editor's or admin's right to read any topic.

    Browsers can't send headers when opening a WebSocket, so the socket URL has
    to carry the credential, and URLs end up in access logs. A ticket that is
    gone once used is harmless there; the access token was not (TAD RISK-12).

    The ticket carries the session's ID, so the socket closes when that session
    ends (ADR-0030)."""
    ticket = secrets.token_urlsafe(32)
    await redis.set(
        f"{WS_TICKET_PREFIX}{ticket}",
        json.dumps(
            {
                "user_id": claims["sub"],
                "role": claims["role"],
                "session_id": claims.get("sid"),
            }
        ),
        ex=WS_TICKET_TTL,
    )
    return {"ticket": ticket, "expires_in": WS_TICKET_TTL}
