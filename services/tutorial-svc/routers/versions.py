# pyright: strict
import json
from datetime import UTC, datetime
from typing import Any

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query
from redis.asyncio import Redis

from db.mongodb import get_db
from db.redis import get_cache, get_redis
from models.addresses import check_tree_addresses
from models.block_props import check_tree_block_props
from techlearn_common.mongo import Database, Document
from techlearn_common.narrow import is_dict
from techlearn_common.paging import Paging
from techlearn_common.problems import Problem
from utils import mqtt_access, retention
from utils.access import can_edit, get_editable_tutorial, oid
from utils.auth import get_current_user
from utils.simulation_sites import check_tree_sites

LOCK_PREFIX = "lock:tutorial:"

router = APIRouter()

# Kept for the nightly run (utils/retention.py); no client needs them.
_INTERNAL = {"pinned_by": 0, "pins_tracked": 0}


async def _assert_version_access(
    tutorial_id: str, user_id: str, role: str, db: Database
) -> None:
    """Raise 403/404 unless the caller may edit the tutorial (utils/access.py)."""
    tutorial = await db.tutorials.find_one({"_id": oid(tutorial_id)}, {"author_id": 1})
    if not tutorial:
        raise HTTPException(status_code=404)
    if not can_edit(tutorial, user_id, role):
        raise HTTPException(status_code=403)


@router.get("/{tutorial_id}/versions")
async def list_versions(
    tutorial_id: str,
    paging: Paging = Depends(),
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_id, role = current_user
    await _assert_version_access(tutorial_id, user_id, role, db)
    versions, total = await paging.find(
        db.versions,
        {"tutorial_id": ObjectId(tutorial_id)},
        [("version_number", -1)],
        {"page_tree": 0, **_INTERNAL},
    )
    for v in versions:
        v["id"] = str(v.pop("_id"))
        v["tutorial_id"] = str(v["tutorial_id"])
        v["created_by"] = str(v.get("created_by"))
    return paging.answer(versions, total)


# Declared before /versions/{version_id}: routes match in order, and "compare"
# would otherwise be read as a version id.
@router.get("/{tutorial_id}/versions/compare")
async def compare_versions(
    tutorial_id: str,
    v1: str = Query(..., description="version id (older)"),
    v2: str = Query(..., description="version id (newer)"),
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_id, role = current_user
    await _assert_version_access(tutorial_id, user_id, role, db)
    tid = oid(tutorial_id)
    from_ver = await db.versions.find_one({"_id": oid(v1), "tutorial_id": tid})
    to_ver = await db.versions.find_one({"_id": oid(v2), "tutorial_id": tid})
    if not from_ver or not to_ver:
        raise HTTPException(status_code=404)

    def index_blocks(page_tree: Any) -> dict[str, dict[str, Any]]:
        result: dict[str, dict[str, Any]] = {}

        def _recurse(blocks: list[dict[str, Any]]) -> None:
            for block in blocks:
                result[block["id"]] = block
                if block.get("children"):
                    _recurse(block["children"])

        layout: list[dict[str, Any]] = (
            page_tree.get("layout", []) if is_dict(page_tree) else []
        )
        _recurse(layout)
        return result

    old_blocks = index_blocks(from_ver.get("page_tree") or {})
    new_blocks = index_blocks(to_ver.get("page_tree") or {})

    old_ids = set(old_blocks)
    new_ids = set(new_blocks)

    changes: list[dict[str, str]] = []

    for bid in new_ids - old_ids:
        b = new_blocks[bid]
        changes.append(
            {
                "op": "add",
                "block_id": bid,
                "type": b.get("type", ""),
                "summary": f"Added {b.get('type', 'block')}",
            }
        )

    for bid in old_ids - new_ids:
        b = old_blocks[bid]
        changes.append(
            {
                "op": "remove",
                "block_id": bid,
                "type": b.get("type", ""),
                "summary": f"Removed {b.get('type', 'block')}",
            }
        )

    for bid in old_ids & new_ids:
        ob, nb = old_blocks[bid], new_blocks[bid]
        if ob != nb:
            diffs: list[str] = []
            for key in set(list(ob.keys()) + list(nb.keys())):
                if ob.get(key) != nb.get(key):
                    diffs.append(key)
            changes.append(
                {
                    "op": "modify",
                    "block_id": bid,
                    "type": nb.get("type", ""),
                    "summary": f"Changed {', '.join(diffs[:3])}{'…' if len(diffs) > 3 else ''}",
                }
            )

    _order = {"remove": 0, "add": 1, "modify": 2}
    changes.sort(key=lambda c: (_order.get(c["op"], 9), c["block_id"]))

    def fmt_ver(v: Document) -> dict[str, Any]:
        return {
            "id": str(v["_id"]),
            "version_number": v["version_number"],
            "type": v.get("type", ""),
            "label": v.get("label"),
            "created_at": v["created_at"].isoformat()
            if hasattr(v.get("created_at"), "isoformat")
            else str(v.get("created_at", "")),
        }

    return {
        "from_version": fmt_ver(from_ver),
        "to_version": fmt_ver(to_ver),
        "changes": changes,
        "stats": {
            "added": sum(1 for c in changes if c["op"] == "add"),
            "removed": sum(1 for c in changes if c["op"] == "remove"),
            "modified": sum(1 for c in changes if c["op"] == "modify"),
        },
    }


@router.get("/{tutorial_id}/versions/{version_id}")
async def get_version(
    tutorial_id: str,
    version_id: str,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_id, role = current_user
    await _assert_version_access(tutorial_id, user_id, role, db)
    version = await db.versions.find_one(
        {"_id": oid(version_id), "tutorial_id": oid(tutorial_id)}, _INTERNAL
    )
    if not version:
        raise HTTPException(status_code=404)
    version["id"] = str(version.pop("_id"))
    version["tutorial_id"] = str(version["tutorial_id"])
    version["created_by"] = str(version.get("created_by"))
    return version


@router.post("/{tutorial_id}/versions/{version_id}/restore")
async def restore_version(
    tutorial_id: str,
    version_id: str,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    user_id, role = current_user
    await get_editable_tutorial(db, tutorial_id, user_id, role)  # TAD RISK-3
    lock_raw = await redis.get(f"{LOCK_PREFIX}{tutorial_id}")
    if not lock_raw:
        raise Problem("lock-needed", "No active lock — acquire lock before restoring")
    lock = json.loads(lock_raw)
    if lock["locked_by_id"] != user_id:
        raise Problem("lock-needed", "You do not hold the lock")

    source = await db.versions.find_one(
        {"_id": oid(version_id), "tutorial_id": oid(tutorial_id)}
    )
    if not source:
        raise HTTPException(status_code=404)
    # A version saved before these checks must pass them to come back
    # (Security model TH-61, TH-63, TH-64, TH-65).
    try:
        page_tree: Document = source.get("page_tree") or {}
        layout = page_tree.get("layout", [])
        check_tree_addresses(layout)
        check_tree_block_props(layout)
        await check_tree_sites(db, layout)
    except ValueError as e:
        raise HTTPException(
            status_code=422, detail=f"This version can't be restored: {e}"
        ) from e

    last = await db.versions.find_one(
        {"tutorial_id": ObjectId(tutorial_id)},
        sort=[("version_number", -1)],
    )
    next_num = (last["version_number"] + 1) if last else 1

    label = f"Restored from v{source['version_number']}"
    result = await db.versions.insert_one(
        {
            "tutorial_id": ObjectId(tutorial_id),
            "version_number": next_num,
            "created_at": datetime.now(UTC),
            "created_by": user_id,
            "label": label,
            "type": "manual",
            "page_tree": source["page_tree"],
            **retention.new_pins(label),
        }
    )
    touched = await db.tutorials.update_one(
        {"_id": ObjectId(tutorial_id)},
        {"$set": {"updated_at": datetime.now(UTC)}},
    )
    if touched.matched_count == 0:
        # Deleted while this was saving: its versions went with it, so this one
        # goes too (DATA_SCHEMA 13.4).
        await db.versions.delete_one({"_id": result.inserted_id})
        raise HTTPException(status_code=404)
    await mqtt_access.topics_changed(get_cache())  # live topics in the builder (SD-2)
    return {
        "restored": True,
        "new_version_number": next_num,
        "version_id": str(result.inserted_id),
    }
