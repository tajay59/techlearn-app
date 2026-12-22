import json
from datetime import UTC, datetime

from bson import ObjectId
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pymongo.errors import DocumentTooLarge, WriteError

from db.mongodb import get_db
from db.redis import get_cache, get_redis
from kafka.producer import publish
from models.page_tree import PageTreeIn
from utils import mqtt_access
from utils.access import get_editable_tutorial
from utils.auth import get_current_user
from utils.simulation_sites import check_tree_sites

# MongoDB's code for a document over 16 MB. The driver refuses one by itself
# (DocumentTooLarge) only when it is some 16 KB over.
_OBJECT_TOO_LARGE = 10334

_AUTOSAVE_CAP = 50  # maximum autosave versions to retain per tutorial


async def _prune_autosaves(tutorial_id: ObjectId, db) -> None:
    """Delete autosave versions beyond the cap, keeping every manual save and
    any version the workflow points at (under review, approved, published)."""
    tutorial = (
        await db.tutorials.find_one(
            {"_id": tutorial_id},
            {"published_version_id": 1, "workflow": 1},
        )
        or {}
    )
    workflow = tutorial.get("workflow") or {}
    pinned = [
        v
        for v in (
            tutorial.get("published_version_id"),
            workflow.get("review_version_id"),
            workflow.get("approved_version_id"),
        )
        if v
    ]
    autosaves = (
        await db.versions.find(
            {"tutorial_id": tutorial_id, "type": "autosave", "_id": {"$nin": pinned}},
            {"_id": 1},
        )
        .sort("version_number", -1)
        .to_list(length=None)
    )
    if len(autosaves) > _AUTOSAVE_CAP:
        ids_to_delete = [v["_id"] for v in autosaves[_AUTOSAVE_CAP:]]
        await db.versions.delete_many({"_id": {"$in": ids_to_delete}})


router = APIRouter()

LOCK_PREFIX = "lock:tutorial:"


@router.get("/by-slug/{slug}/page-tree")
async def get_published_page_tree(slug: str, db=Depends(get_db)):
    tutorial = await db.tutorials.find_one({"slug": slug, "status": "published"})
    if not tutorial:
        raise HTTPException(status_code=404)
    if not tutorial.get("published_version_id"):
        raise HTTPException(status_code=404, detail="No published version")
    version = await db.versions.find_one({"_id": tutorial["published_version_id"]})
    if not version:
        raise HTTPException(status_code=404)
    return version["page_tree"]


@router.get("/{tutorial_id}/page-tree")
async def get_page_tree(
    tutorial_id: str,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
    redis=Depends(get_redis),
):
    """The latest saved draft: for the author, editors and admins only (TAD RISK-4)."""
    user_id, role = current_user
    tutorial = await get_editable_tutorial(db, tutorial_id, user_id, role)
    lock_raw = await redis.get(f"{LOCK_PREFIX}{tutorial_id}")
    if lock_raw:
        lock = json.loads(lock_raw)
        if lock["locked_by_id"] != user_id and role not in ("editor", "admin"):
            raise HTTPException(
                status_code=423,
                detail={"locked_by": lock["locked_by_name"], "since": lock["since"]},
            )

    version = await db.versions.find_one(
        {"tutorial_id": tutorial["_id"]},
        sort=[("version_number", -1)],
    )
    if not version:
        return {"schema_version": "1.0", "layout": []}
    return version["page_tree"]


@router.put("/{tutorial_id}/page-tree", status_code=200)
async def save_page_tree(
    tutorial_id: str,
    body: PageTreeIn,
    background_tasks: BackgroundTasks,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
    redis=Depends(get_redis),
):
    """Save a new version. Allowed in every status (ADR-0009): a save never
    changes the version under review, the approved version or the published one."""
    user_id, role = current_user
    tutorial = await get_editable_tutorial(db, tutorial_id, user_id, role)
    lock_raw = await redis.get(f"{LOCK_PREFIX}{tutorial_id}")
    if not lock_raw:
        raise HTTPException(
            status_code=423, detail="No active lock — acquire lock before saving"
        )
    lock = json.loads(lock_raw)
    if lock["locked_by_id"] != user_id:
        raise HTTPException(status_code=423, detail="You do not hold the lock")

    save_type = body.save_type
    label = body.label
    page_tree_doc = body.tree_doc()

    # Simulations only from the sites an admin allows (Security model SD-7).
    try:
        await check_tree_sites(db, page_tree_doc.get("layout") or [])
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e

    last = await db.versions.find_one(
        {"tutorial_id": tutorial["_id"]},
        sort=[("version_number", -1)],
    )
    next_num = (last["version_number"] + 1) if last else 1

    try:
        result = await db.versions.insert_one(
            {
                "tutorial_id": tutorial["_id"],
                "version_number": next_num,
                "created_at": datetime.now(UTC),
                "created_by": user_id,
                "label": label,
                "type": save_type,
                "page_tree": page_tree_doc,
                "diff_summary": "",
            }
        )
    except (DocumentTooLarge, WriteError) as e:
        if isinstance(e, WriteError) and e.code != _OBJECT_TOO_LARGE:
            raise
        raise HTTPException(
            status_code=422, detail="The page is too large to save: at most 16 MB"
        ) from e

    touched = await db.tutorials.update_one(
        {"_id": tutorial["_id"]},
        {"$set": {"updated_at": datetime.now(UTC)}},
    )
    if touched.matched_count == 0:
        # Deleted while this was saving: its versions went with it, so this one
        # goes too (DATA_SCHEMA 13.4).
        await db.versions.delete_one({"_id": result.inserted_id})
        raise HTTPException(status_code=404)

    if save_type == "autosave":
        background_tasks.add_task(_prune_autosaves, tutorial["_id"], db)

    await mqtt_access.topics_changed(get_cache())  # live topics in the builder (SD-2)
    await publish("tutorial.saved", {"tutorial_id": tutorial_id, "author_id": user_id})
    return {
        "saved": True,
        "version_number": next_num,
        "version_id": str(result.inserted_id),
    }
