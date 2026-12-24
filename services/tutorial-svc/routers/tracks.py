import json
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from pymongo.errors import ExecutionTimeout

from db.mongodb import get_db
from db.redis import get_cache
from models.tutorial import TrackCreate, TrackResponse, TrackUpdate
from techlearn_common.audit import changed_fields, record
from techlearn_common.mongo import object_id
from techlearn_common.problems import Problem
from utils import home_counts
from utils.auth import get_current_user
from utils.published_cache import invalidate_published_cache

router = APIRouter()


def _serialize(t: dict) -> dict:
    t["id"] = str(t.pop("_id"))
    return t


@router.get("", response_model=list[TrackResponse])
async def list_tracks(db=Depends(get_db), cache=Depends(get_cache)):
    """Public — returns all tracks ordered by `order` field, each with its
    number of published tutorials. Cached for five minutes (roadmap P1-25)."""
    cached = await home_counts.cache_get(cache, home_counts.TRACKS_CACHE_KEY)
    if cached:
        return json.loads(cached)
    try:
        tracks = (
            await db.tracks.find({})
            .sort("order", 1)
            .max_time_ms(home_counts.HEAVY_QUERY_MS)
            .to_list(length=100)
        )
        counts = await home_counts.published_counts_by_track(db)
    except ExecutionTimeout as exc:
        raise HTTPException(
            status_code=503, detail="The site is busy. Try again in a moment."
        ) from exc
    result = []
    for t in tracks:
        track = _serialize(t)
        track["tutorial_count"] = counts.of(track)
        result.append(TrackResponse(**track).model_dump())
    await home_counts.cache_set(cache, home_counts.TRACKS_CACHE_KEY, result)
    return result


@router.post("", response_model=TrackResponse, status_code=201)
async def create_track(
    body: TrackCreate,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
    cache=Depends(get_cache),
):
    _, role = current_user
    if role not in ("editor", "admin"):
        raise HTTPException(status_code=403)
    existing = await db.tracks.find_one({"slug": body.slug})
    if existing:
        raise Problem(
            "already-exists", "Another track already has this address", field="slug"
        )
    doc = {
        **body.model_dump(),
        "created_at": datetime.now(UTC),
        "updated_at": datetime.now(UTC),
    }
    result = await db.tracks.insert_one(doc)
    doc["_id"] = result.inserted_id
    await record(db, current_user, "track.create", result.inserted_id, name=doc["name"])
    doc["tutorial_count"] = 0
    await home_counts.cache_delete(cache, home_counts.TRACKS_CACHE_KEY)
    return _serialize(doc)


@router.put("/{track_id}", response_model=TrackResponse)
async def update_track(
    track_id: str,
    body: TrackUpdate,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
    cache=Depends(get_cache),
):
    _, role = current_user
    if role not in ("editor", "admin"):
        raise HTTPException(status_code=403)
    update = {k: v for k, v in body.model_dump(exclude_none=True).items()}
    update["updated_at"] = datetime.now(UTC)
    oid = object_id(track_id)
    result = await db.tracks.find_one_and_update(
        {"_id": oid},
        {"$set": update},
        return_document=False,  # the track as it was, for its old name
    )
    if not result:
        raise HTTPException(status_code=404)
    old_name = result["name"]
    changed = changed_fields(result, update)
    result.update(update)
    if changed:
        await record(
            db,
            current_user,
            "track.update",
            oid,
            name=result["name"],
            changed_fields=changed,
        )
    if result["name"] != old_name:
        # The track's tutorials carry its name as their category, which lists,
        # the Learn page and search filter on: they follow the rename. Those
        # without an ID yet are found by the old name and get the ID too.
        await db.tutorials.update_many(
            {"$or": [{"track_id": oid}, {"track_id": None, "category": old_name}]},
            {"$set": {"category": result["name"], "track_id": oid}},
        )
        # Published series carry the name too, for search's track filter.
        await db.series.update_many(
            {"listing.track_id": oid}, {"$set": {"listing.category": result["name"]}}
        )
        await invalidate_published_cache(cache)
    await home_counts.cache_delete(cache, home_counts.TRACKS_CACHE_KEY)
    serialized = _serialize(result)
    # (This used the name as a pattern unescaped, so a name such as "C++"
    # failed and ".*" counted every tutorial.) The change is saved either way:
    # if counting takes too long, the response has no count, and the admin
    # page reloads the list.
    try:
        counts = await home_counts.published_counts_by_track(db)
        serialized["tutorial_count"] = counts.of(serialized)
    except ExecutionTimeout:
        pass
    return serialized


@router.delete("/{track_id}", status_code=204)
async def delete_track(
    track_id: str,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
    cache=Depends(get_cache),
):
    _, role = current_user
    if role != "admin":
        raise HTTPException(status_code=403)
    oid = object_id(track_id)
    deleted = await db.tracks.find_one_and_delete({"_id": oid})
    if deleted is None:
        raise HTTPException(status_code=404)
    await record(db, current_user, "track.delete", oid, name=deleted.get("name") or "")
    # Its tutorials lose the link (decision C-2); their category stays as text.
    await db.tutorials.update_many({"track_id": oid}, {"$set": {"track_id": None}})
    await db.series.update_many(
        {"listing.track_id": oid},
        {"$set": {"listing.track_id": None, "listing.category": None}},
    )
    await home_counts.cache_delete(cache, home_counts.TRACKS_CACHE_KEY)
