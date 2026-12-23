import hashlib
import json
import math
from datetime import UTC, datetime

import structlog
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError, ExecutionTimeout
from redis.asyncio import Redis

from db.mongodb import get_db
from db.redis import get_cache, get_redis
from kafka.producer import publish
from models.details import TutorialCreate, TutorialUpdate
from models.tutorial import TutorialResponse, TutorialTheme
from routers.locks import LOCK_PREFIX
from techlearn_common.problems import Problem
from techlearn_common.times import json_default
from utils import home_counts, mqtt_access
from utils.access import get_editable_tutorial, oid, own_id
from utils.auth import get_current_user
from utils.details import (
    check_may_change_details,
    details_update,
    field_error,
    resolve_track,
)
from utils.slug import generate_slug

PUBLISHED_LIST_CACHE_TTL = 60  # seconds
PUBLISHED_CATS_CACHE_KEY = "tutorials:categories"
PUBLISHED_CATS_CACHE_TTL = 300  # seconds

# Minimal projection for homepage cards — excludes large fields not needed in listings
_LIST_PROJECTION = {
    "search_text": 0,
    "interactivity_rules": 0,
    "blocks": 0,
    "workflow": 0,
}


def _published_cache_key(
    category: str | None, tags: str | None, page: int, per_page: int
) -> str:
    fingerprint = json.dumps([category, tags, page, per_page], sort_keys=True)
    digest = hashlib.md5(fingerprint.encode(), usedforsecurity=False).hexdigest()
    return f"tutorials:published:{digest}"


async def invalidate_published_cache(cache: Redis) -> None:
    """Wipe all published-list and category caches, and the home page's track
    counts and stats. Called by publish/unpublish transitions.

    (It used to loop on SCAN until the cursor equalled b"0", but redis-py returns
    an int, so publishing never finished.)"""
    try:
        keys = [
            key
            async for key in cache.scan_iter(match="tutorials:published:*", count=100)
        ]
        keys += [
            PUBLISHED_CATS_CACHE_KEY,
            home_counts.TRACKS_CACHE_KEY,
            home_counts.PUBLIC_STATS_CACHE_KEY,
        ]
        keys.append(mqtt_access.PUBLIC_KEY)  # the live topics readers may see (SD-2)
        await cache.delete(*keys)
    except Exception:
        pass
    await mqtt_access.topics_changed(cache)  # and the ones mqtt-svc subscribes to


async def _cache_get(cache, key: str):
    """A cache that can't be read is a miss, not an error (TAD section 13.2)."""
    try:
        return await cache.get(key)
    except Exception:
        return None


router = APIRouter()
log = structlog.get_logger()


def _serialize(t: dict) -> dict:
    from bson import ObjectId as _OID

    def _conv(v):
        if isinstance(v, _OID):
            return str(v)
        if isinstance(v, dict):
            return {k: _conv(val) for k, val in v.items()}
        if isinstance(v, list):
            return [_conv(i) for i in v]
        return v

    t = _conv(t)
    t["id"] = t.pop("_id")
    if "metadata" not in t or t["metadata"] is None:
        t["metadata"] = {}
    return t


async def _enrich_with_authors(tutorials: list[dict], db) -> list[dict]:
    """Attach author_name by joining against the users collection."""
    author_ids = list(
        {
            ObjectId(t["author_id"])
            for t in tutorials
            if t.get("author_id") and ObjectId.is_valid(t["author_id"])
        }
    )
    if not author_ids:
        return tutorials
    users = await db.users.find(
        {"_id": {"$in": author_ids}},
        {"_id": 1, "full_name": 1, "username": 1},
    ).to_list(length=len(author_ids))
    user_map = {str(u["_id"]): u.get("full_name") or u.get("username") for u in users}
    for t in tutorials:
        t["author_name"] = user_map.get(t.get("author_id"))
    return tutorials


@router.get("", response_model=list[TutorialResponse])
async def list_tutorials(
    status_filter: str | None = Query(default=None, alias="status"),
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    user_id, role = current_user
    if role not in ("author", "editor", "admin"):
        raise HTTPException(status_code=403)
    query: dict = {"status": status_filter} if status_filter else {}
    if role == "author":
        query["author_id"] = own_id(user_id)  # for their Dashboard (PRD PUB-6)
    tutorials = await db.tutorials.find(query).to_list(length=200)
    return [_serialize(t) for t in tutorials]


@router.post("", response_model=TutorialResponse, status_code=201)
async def create_tutorial(
    body: TutorialCreate,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    user_id, role = current_user
    if role not in ("author", "editor", "admin"):
        raise HTTPException(status_code=403)
    category, track_id = await resolve_track(db, body.category)
    slug = await generate_slug(body.title, db)
    doc = {
        "slug": slug,
        "title": body.title,
        "subtitle": body.subtitle,
        "description": body.description,
        "category": category,
        "track_id": track_id,
        "tags": body.tags,
        "author_id": user_id,
        "status": "draft",
        "current_version_id": None,
        "published_version_id": None,
        "search_text": "",
        "created_at": datetime.now(UTC),
        "updated_at": datetime.now(UTC),
        "published_at": None,
        "metadata": body.metadata.model_dump(exclude_none=True),
        "workflow": {},
        "interactivity_rules": [],
    }
    result = await db.tutorials.insert_one(doc)
    doc["_id"] = result.inserted_id
    await publish(
        "tutorial.saved", {"tutorial_id": str(result.inserted_id), "author_id": user_id}
    )
    return _serialize(doc)


@router.get("/public/stats")
async def public_stats(db=Depends(get_db), cache=Depends(get_cache)):
    """Public endpoint — no auth required. Used by the homepage stats bar.
    Cached for five minutes (roadmap P1-25)."""
    cached = await home_counts.cache_get(cache, home_counts.PUBLIC_STATS_CACHE_KEY)
    if cached:
        return json.loads(cached)
    try:
        stats = await home_counts.public_stats(db)
    except ExecutionTimeout as exc:
        raise HTTPException(
            status_code=503, detail="The site is busy. Try again in a moment."
        ) from exc
    await home_counts.cache_set(cache, home_counts.PUBLIC_STATS_CACHE_KEY, stats)
    return stats


@router.get("/categories")
async def list_categories(db=Depends(get_db), redis=Depends(get_cache)):
    """Published tutorial category counts. Used by the homepage filter pills."""
    cached = await _cache_get(redis, PUBLISHED_CATS_CACHE_KEY)
    if cached:
        return json.loads(cached)

    pipeline = [
        {"$match": {"status": "published", "category": {"$ne": None}}},
        {"$group": {"_id": "$category", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
    ]
    cursor = await db.tutorials.aggregate(pipeline)
    rows = await cursor.to_list(length=100)
    result = [{"category": r["_id"], "count": r["count"]} for r in rows if r["_id"]]

    try:
        await redis.setex(
            PUBLISHED_CATS_CACHE_KEY, PUBLISHED_CATS_CACHE_TTL, json.dumps(result)
        )
    except Exception:
        pass

    return result


@router.get("/published")
async def list_published(
    category: str = Query(default=None),
    tags: str = Query(default=None),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    db=Depends(get_db),
    redis=Depends(get_cache),
):
    cache_key = _published_cache_key(category, tags, page, per_page)
    cached = await _cache_get(redis, cache_key)
    if cached:
        return json.loads(cached)

    match: dict = {"status": "published"}
    if category:
        match["category"] = category
    if tags:
        match["tags"] = {"$in": tags.split(",")}

    skip = (page - 1) * per_page

    # $facet buffers its input (up to 100 MB), so the large fields are dropped
    # before it: with whole tutorials, a few cache misses at once pushed
    # MongoDB past its memory limit (roadmap P1-25).
    pipeline = [
        {"$match": match},
        {"$project": _LIST_PROJECTION},
        {
            "$facet": {
                "items": [
                    # _id settles ties: tutorials published in the same instant (a
                    # bulk import) otherwise change order between pages, and the
                    # pages repeat some and never show others.
                    {"$sort": {"published_at": -1, "_id": -1}},
                    {"$skip": skip},
                    {"$limit": per_page},
                ],
                "meta": [{"$count": "total"}],
            }
        },
    ]

    cursor = await db.tutorials.aggregate(pipeline)
    result = await cursor.to_list(length=1)
    facet = result[0] if result else {"items": [], "meta": []}

    total = facet["meta"][0]["total"] if facet["meta"] else 0
    serialized = [_serialize(t) for t in facet["items"]]
    serialized = await _enrich_with_authors(serialized, db)
    pages = max(1, math.ceil(total / per_page))

    payload = {
        "data": serialized,
        "meta": {"total": total, "page": page, "per_page": per_page, "pages": pages},
    }

    try:
        await redis.setex(
            cache_key,
            PUBLISHED_LIST_CACHE_TTL,
            json.dumps(payload, default=json_default),
        )
    except Exception:
        pass

    return payload


@router.get("/admin/analytics")
async def get_analytics(
    days: int = Query(default=7, ge=1, le=365),
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    _, role = current_user
    if role not in ("editor", "admin"):
        raise HTTPException(status_code=403)

    from datetime import timedelta

    now = datetime.now(UTC)
    window_start = now - timedelta(days=days)

    # Per-tutorial stats (all-time for table)
    pipeline = [
        {
            "$group": {
                "_id": "$tutorial_id",
                "readers": {"$sum": 1},
                "avg_read_pct": {"$avg": "$read_percentage"},
                "completed_count": {"$sum": {"$cond": ["$completed", 1, 0]}},
                "total_time_secs": {"$sum": "$time_spent_seconds"},
                "last_activity": {"$max": "$last_accessed"},
            }
        },
        {"$sort": {"readers": -1}},
        {"$limit": 50},
    ]
    rows_cursor = await db.progress.aggregate(pipeline)
    rows = await rows_cursor.to_list(length=50)

    tut_ids = [r["_id"] for r in rows if r["_id"]]
    try:
        tutorials = await db.tutorials.find(
            {"_id": {"$in": tut_ids}},
            {"title": 1, "slug": 1, "status": 1, "category": 1},
        ).to_list(length=50)
        tut_map = {str(t["_id"]): t for t in tutorials}
    except Exception:
        tut_map = {}

    result = []
    for i, r in enumerate(rows):
        tid = str(r["_id"]) if r["_id"] else None
        tut = tut_map.get(tid, {})
        result.append(
            {
                "tutorial_id": tid,
                "code": f"TUT-{(i + 1):03d}",
                "title": tut.get("title", "Unknown"),
                "slug": tut.get("slug"),
                "status": tut.get("status"),
                "track": (tut.get("category") or "").upper() or None,
                "readers": r["readers"],
                "avg_read_pct": round(r["avg_read_pct"] or 0, 1),
                "completed_count": r["completed_count"],
                "total_time_secs": r["total_time_secs"] or 0,
                "last_activity": r["last_activity"].isoformat()
                if r.get("last_activity")
                else None,
            }
        )

    # Window-scoped totals for KPI cards
    window_readers = await db.progress.distinct(
        "user_id", {"last_accessed": {"$gte": window_start}}
    )
    total_readers = await db.progress.distinct("user_id")
    total_completed = await db.progress.count_documents({"completed": True})

    # Avg read progress across all active progress docs in window
    avg_pipeline = [
        {"$match": {"last_accessed": {"$gte": window_start}}},
        {"$group": {"_id": None, "avg": {"$avg": "$read_percentage"}}},
    ]
    avg_cursor = await db.progress.aggregate(avg_pipeline)
    avg_rows = await avg_cursor.to_list(length=1)
    avg_read_pct = round(avg_rows[0]["avg"], 1) if avg_rows else 0.0

    # Completion rate in window: completions / unique readers
    window_completed = await db.progress.count_documents(
        {
            "completed": True,
            "completed_at": {"$gte": window_start},
        }
    )
    completion_rate = (
        round((window_completed / len(window_readers) * 100), 1)
        if window_readers
        else 0.0
    )

    # Total reading hours in window
    hours_pipeline = [
        {"$match": {"last_accessed": {"$gte": window_start}}},
        {"$group": {"_id": None, "total": {"$sum": "$time_spent_seconds"}}},
    ]
    hours_cursor2 = await db.progress.aggregate(hours_pipeline)
    hours_rows = await hours_cursor2.to_list(length=1)
    total_hours = round((hours_rows[0]["total"] / 3600), 1) if hours_rows else 0.0

    # Daily unique sign-ins (reading ≥1 block) for bar chart — last `days` days
    daily_pipeline = [
        {
            "$match": {
                "last_accessed": {"$gte": window_start},
                "read_percentage": {"$gt": 0},
            }
        },
        {
            "$group": {
                "_id": {
                    "y": {"$year": "$last_accessed"},
                    "m": {"$month": "$last_accessed"},
                    "d": {"$dayOfMonth": "$last_accessed"},
                    "u": "$user_id",
                },
            }
        },
        {
            "$group": {
                "_id": {"y": "$_id.y", "m": "$_id.m", "d": "$_id.d"},
                "count": {"$sum": 1},
            }
        },
        {"$sort": {"_id.y": 1, "_id.m": 1, "_id.d": 1}},
    ]
    daily_cursor = await db.progress.aggregate(daily_pipeline)
    daily_rows = await daily_cursor.to_list(length=400)

    # Build a full date-keyed map so frontend gets every day
    daily_map: dict[str, int] = {}
    for row in daily_rows:
        key = f"{row['_id']['y']}-{row['_id']['m']:02d}-{row['_id']['d']:02d}"
        daily_map[key] = row["count"]

    daily_series = []
    for offset in range(days - 1, -1, -1):
        day = now - timedelta(days=offset)
        key = day.strftime("%Y-%m-%d")
        daily_series.append({"date": key, "learners": daily_map.get(key, 0)})

    return {
        "tutorials": result,
        "totals": {
            "unique_readers": len(total_readers),
            "completed": total_completed,
        },
        "kpis": {
            "active_learners": len(window_readers),
            "avg_read_pct": avg_read_pct,
            "completion_rate": completion_rate,
            "total_hours": total_hours,
        },
        "daily_series": daily_series,
    }


@router.get("/by-slug/{slug}")
async def get_by_slug(slug: str, db=Depends(get_db)):
    # Public: leave out the search text and the workflow (who reviewed what).
    tutorial = await db.tutorials.find_one(
        {"slug": slug, "status": "published"},
        {"search_text": 0, "workflow": 0},
    )
    if not tutorial:
        raise HTTPException(status_code=404)
    return _serialize(tutorial)


@router.get("/{tutorial_id}", response_model=TutorialResponse)
async def get_tutorial(
    tutorial_id: str,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    user_id, role = current_user
    tutorial = await db.tutorials.find_one({"_id": oid(tutorial_id)})
    if not tutorial:
        raise HTTPException(status_code=404)
    is_owner = str(tutorial["author_id"]) == user_id
    if not is_owner and role not in ("editor", "admin"):
        raise HTTPException(status_code=403)
    return _serialize(tutorial)


@router.put("/{tutorial_id}", response_model=TutorialResponse)
async def update_tutorial(
    tutorial_id: str,
    body: TutorialUpdate,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
    cache=Depends(get_cache),
):
    """Change the details sent in the body; see utils/details.py for the rules."""
    user_id, role = current_user
    tutorial = await get_editable_tutorial(db, tutorial_id, user_id, role)
    check_may_change_details(tutorial, role)
    update = await details_update(db, tutorial, body)
    if not update:
        return _serialize(tutorial)
    update["updated_at"] = datetime.now(UTC)
    try:
        # Only if it is still in the status the rules were checked against:
        # a submit or publish at the same moment wins.
        result = await db.tutorials.find_one_and_update(
            {"_id": tutorial["_id"], "status": tutorial["status"]},
            {"$set": update},
            return_document=ReturnDocument.AFTER,
        )
    except DuplicateKeyError as exc:
        raise field_error(
            409, "slug", "Another tutorial already has this address"
        ) from exc
    if result is None:
        raise Problem(
            "edited-meanwhile", "The tutorial changed meanwhile; reload and try again"
        )
    if tutorial.get("status") == "published":
        # Its title, category or tags are in the cached lists and counts.
        await invalidate_published_cache(cache)
    return _serialize(result)


async def _delete_what_belongs_to(db, redis, tutorial_id: ObjectId) -> None:
    """What goes with a deleted tutorial (DATA_SCHEMA 13.4, D-5): its versions,
    readers' progress, the notifications about it and its editing lock.

    The tutorial goes first, so a failure here leaves only documents that
    nothing reaches; scripts/migrations/0002-tutorial-orphans.py, which can be
    run at any time, removes them. A lock left behind expires by itself
    (LOCK_TTL in routers/locks.py). A save that was under way writes its
    version, finds the tutorial gone and takes the version back
    (routers/pages.py, routers/versions.py); progress and notifications
    written meanwhile are taken back the same way (routers/progress.py,
    kafka/consumer.py). Older documents may hold the ID as a string, so both
    forms are matched."""
    either = {"tutorial_id": {"$in": [tutorial_id, str(tutorial_id)]}}
    await db.versions.delete_many(either)
    await db.progress.delete_many(either)
    await db.notifications.delete_many(either)
    await redis.delete(f"{LOCK_PREFIX}{tutorial_id}")


@router.delete("/{tutorial_id}", status_code=204)
async def delete_tutorial(
    tutorial_id: str,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
    cache=Depends(get_cache),
    redis=Depends(get_redis),
):
    _, role = current_user
    if role != "admin":
        raise HTTPException(status_code=403)
    deleted = await db.tutorials.find_one_and_delete(
        {"_id": oid(tutorial_id)}, projection={"status": 1}
    )
    if deleted is None:
        raise HTTPException(status_code=404)
    if deleted.get("status") == "published":
        await invalidate_published_cache(cache)
    else:
        await mqtt_access.topics_changed(cache)  # its draft's live topics (SD-2)
    try:
        await _delete_what_belongs_to(db, redis, deleted["_id"])
    except Exception:
        # The tutorial is gone either way, so the request succeeds. Nothing
        # reaches what is left, and running the 0002 migration removes it.
        log.exception(
            "tutorial_cleanup_failed",
            tutorial_id=str(deleted["_id"]),
            fix="scripts/migrations/0002-tutorial-orphans.py",
        )


@router.patch("/{tutorial_id}/theme", response_model=TutorialResponse)
async def update_tutorial_theme(
    tutorial_id: str,
    body: TutorialTheme,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    """Set the tutorial's fonts. They follow the rule of the other details:
    nothing an author does changes a page under review or already live."""
    user_id, role = current_user
    tutorial = await get_editable_tutorial(db, tutorial_id, user_id, role)
    check_may_change_details(tutorial, role)
    result = await db.tutorials.find_one_and_update(
        {"_id": tutorial["_id"], "status": tutorial["status"]},
        {"$set": {"theme": body.model_dump(), "updated_at": datetime.now(UTC)}},
        return_document=ReturnDocument.AFTER,
    )
    if result is None:
        raise Problem(
            "edited-meanwhile", "The tutorial changed meanwhile; reload and try again"
        )
    return _serialize(result)
