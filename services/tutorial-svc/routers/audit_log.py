"""The audit log, for admins (Data Schema 5.18, PRD PUB-7).

Every service adds its own entries (`techlearn_common.audit`); this service
owns the collection and is the only one that reads it.
"""

from typing import Annotated

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query

from db.mongodb import get_db
from models.audit_log import AuditEntry
from techlearn_common.audit import Action, TargetType
from techlearn_common.mongo import either_form
from techlearn_common.paging import Page, Paging
from utils.auth import get_current_user

router = APIRouter()


async def _names(db, ids: set[str]) -> dict[str, str]:
    """What these people are called now. A deleted account keeps its name."""
    people = [ObjectId(i) for i in ids if ObjectId.is_valid(i)]
    if not people:
        return {}
    users = await db.users.find(
        {"_id": {"$in": people}}, {"full_name": 1, "username": 1}
    ).to_list(length=len(people))
    return {str(u["_id"]): u.get("full_name") or u.get("username") or "" for u in users}


def _entry_out(entry: dict, names: dict[str, str]) -> dict:
    details = dict(entry.get("details") or {})
    name = details.pop("name", None)
    if entry["target_type"] == "user":
        name = names.get(entry["target_id"])
    actor_id = str(entry["actor_id"]) if entry.get("actor_id") else None
    return {
        "id": str(entry["_id"]),
        "at": entry["at"],
        "action": entry["action"],
        "actor": {
            "id": actor_id,
            "name": (names.get(actor_id) or None) if actor_id else None,
            "role": entry["actor_role"],
        },
        "target": {
            "type": entry["target_type"],
            "id": entry["target_id"],
            "name": name or None,
        },
        "details": details,
    }


@router.get("", response_model=Page[AuditEntry], response_model_exclude_unset=True)
async def list_audit_log(
    action: Annotated[list[Action] | None, Query()] = None,
    target_type: Annotated[list[TargetType] | None, Query()] = None,
    target_id: Annotated[str | None, Query(max_length=64)] = None,
    actor_id: Annotated[str | None, Query(max_length=64)] = None,
    paging: Paging = Depends(),
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    """Newest first. The filters are combined; one given several times matches
    any of its values."""
    _, role = current_user
    if role != "admin":
        raise HTTPException(status_code=403)
    query: dict = {}
    if action:
        query["action"] = {"$in": action}
    if target_type:
        query["target_type"] = {"$in": target_type}
    if target_id:
        query["target_id"] = target_id
    if actor_id:
        query["actor_id"] = either_form(actor_id)
    entries, total = await paging.find(db.audit_log, query, [("at", -1), ("_id", -1)])
    people = {str(e["actor_id"]) for e in entries if e.get("actor_id")}
    people |= {e["target_id"] for e in entries if e["target_type"] == "user"}
    names = await _names(db, people)
    return paging.answer([_entry_out(e, names) for e in entries], total)
