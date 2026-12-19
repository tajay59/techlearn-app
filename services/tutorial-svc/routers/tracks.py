from fastapi import APIRouter, Depends, HTTPException
from bson import ObjectId
from datetime import datetime, timezone
import json
from pymongo.errors import ExecutionTimeout
from db.mongodb import get_db
from db.redis import get_cache
from models.tutorial import TrackCreate, TrackUpdate, TrackResponse
from utils.auth import get_current_user
from utils import home_counts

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
        tracks = await db.tracks.find({}).sort("order", 1).max_time_ms(home_counts.HEAVY_QUERY_MS).to_list(length=100)
        counts = await home_counts.published_counts_by_category(db)
    except ExecutionTimeout:
        raise HTTPException(status_code=503, detail="The site is busy. Try again in a moment.")
    result = []
    for t in tracks:
        track = _serialize(t)
        track["tutorial_count"] = home_counts.track_count(counts, track["name"])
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
        raise HTTPException(status_code=409, detail="slug already exists")
    doc = {
        **body.model_dump(),
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    }
    result = await db.tracks.insert_one(doc)
    doc["_id"] = result.inserted_id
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
    update["updated_at"] = datetime.now(timezone.utc)
    result = await db.tracks.find_one_and_update(
        {"_id": ObjectId(track_id)},
        {"$set": update},
        return_document=True,
    )
    if not result:
        raise HTTPException(status_code=404)
    await home_counts.cache_delete(cache, home_counts.TRACKS_CACHE_KEY)
    serialized = _serialize(result)
    # (This used the name as a pattern unescaped, so a name such as "C++"
    # failed and ".*" counted every tutorial.) The change is saved either way:
    # if counting takes too long, the response has no count, and the admin
    # page reloads the list.
    try:
        counts = await home_counts.published_counts_by_category(db)
        serialized["tutorial_count"] = home_counts.track_count(counts, serialized["name"])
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
    result = await db.tracks.delete_one({"_id": ObjectId(track_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404)
    await home_counts.cache_delete(cache, home_counts.TRACKS_CACHE_KEY)
