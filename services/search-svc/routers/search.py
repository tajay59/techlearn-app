import asyncio
import copy
import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo.errors import ExecutionTimeout, OperationFailure

from db.mongodb import get_db
from utils.ttl_cache import TTLCache

router = APIRouter()

# Search used to count every match on every request and had no time limit, so
# a few searches a second brought MongoDB down (load test report PSR-3,
# roadmap P1-25). Now:
# - the total stops counting at SEARCH_TOTAL_CAP, and pages beyond it are
#   empty ("1,000+ results" in the interface);
# - MongoDB stops a search after SEARCH_MAX_TIME_MS, and the reader gets 503;
# - each result page is cached in this worker for CACHE_TTL seconds;
# - only SEARCH_CONCURRENCY uncached searches per worker query MongoDB at
#   once. A $text query holds every matching tutorial in MongoDB's memory
#   while it scores them (about 110 MB for a common word among 10,000
#   tutorials), so two or three at once pushed MongoDB past its memory limit
#   on the shared server's profile. A search that can't start within
#   SEARCH_QUEUE_SECONDS gets 503.
SEARCH_TOTAL_CAP = 1000
SEARCH_MAX_TIME_MS = 3000
SEARCH_CONCURRENCY = 1
SEARCH_QUEUE_SECONDS = 3
CACHE_TTL = 60
CACHE_SIZE = 512

results_cache = TTLCache(maxsize=CACHE_SIZE, ttl=CACHE_TTL)
search_slots = asyncio.Semaphore(SEARCH_CONCURRENCY)
BUSY = "Search is busy. Try again in a moment."
# Series shown above the first page of tutorials (PRD SER-4).
SERIES_LIMIT = 6


def cache_key(
    q: str,
    category: str | None,
    tags: str | None,
    difficulty: str | None,
    page: int,
    per_page: int,
) -> str:
    # $text matching ignores case, so the same words in another case share an entry.
    return json.dumps([q.strip().lower(), category, tags, difficulty, page, per_page])


async def find_series(
    db, q: str, category: str | None, tags: str | None, difficulty: str | None
) -> list[dict]:
    """Published series that match, from the copy of each one's published
    page that tutorial-svc keeps in `series.listing` (Data Schema 5.20).

    Series have no tags, so a tag filter finds none. A series' text index is
    made by tutorial-svc at start-up; until it exists (a newer search-svc
    beside an older tutorial-svc) the search still works, without series."""
    if tags:
        return []
    query: dict = {"status": "published"}
    if q:
        query["$text"] = {"$search": q}
    if category:
        query["listing.category"] = category
    if difficulty:
        query["listing.difficulty"] = difficulty
    projection: dict[str, Any] = {"slug": 1, "listing": 1, "published_at": 1}
    sort = [("published_at", -1)]
    if q:
        projection["score"] = {"$meta": "textScore"}
        sort = [("score", {"$meta": "textScore"})]
    try:
        docs = await (
            db.series.find(query, projection)
            .sort(sort)
            .limit(SERIES_LIMIT)
            .max_time_ms(SEARCH_MAX_TIME_MS)
            .to_list(length=SERIES_LIMIT)
        )
    except OperationFailure as e:
        if isinstance(e, ExecutionTimeout):
            raise
        return []
    out = []
    for d in docs:
        listing = d.get("listing") or {}
        out.append(
            {
                "id": str(d["_id"]),
                "slug": d["slug"],
                "title": listing.get("title") or "",
                "summary": listing.get("summary") or "",
                "cover_asset_id": listing.get("cover_asset_id"),
                "difficulty": listing.get("difficulty"),
                "category": listing.get("category"),
                "tutorial_count": listing.get("tutorial_count") or 0,
                "published_at": d.get("published_at"),
            }
        )
    return out


@router.get("/search")
async def search(
    q: str = Query(default=""),
    category: str | None = Query(default=None),
    tags: str | None = Query(default=None),
    difficulty: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    db=Depends(get_db),
):
    q = q.strip()
    key = cache_key(q, category, tags, difficulty, page, per_page)
    cached = results_cache.get(key)
    if cached is not None:
        return copy.deepcopy(cached)

    query: dict = {"status": "published"}
    if q:
        query["$text"] = {"$search": q}
    if category:
        query["category"] = category
    if tags:
        query["tags"] = {"$in": tags.split(",")}
    if difficulty:
        query["metadata.difficulty"] = difficulty

    projection: dict[str, Any] = {
        "slug": 1,
        "title": 1,
        "subtitle": 1,
        "description": 1,
        "category": 1,
        "tags": 1,
        "published_at": 1,
        "metadata.difficulty": 1,
    }
    if q:
        projection["score"] = {"$meta": "textScore"}

    skip = (page - 1) * per_page
    sort = [("score", {"$meta": "textScore"})] if q else [("published_at", -1)]

    slots = search_slots
    try:
        await asyncio.wait_for(slots.acquire(), SEARCH_QUEUE_SECONDS)
    except TimeoutError as exc:
        raise HTTPException(status_code=503, detail=BUSY) from exc
    try:
        # The search that held the slot may have been this same one.
        cached = results_cache.get(key)
        if cached is not None:
            return copy.deepcopy(cached)
        total = await db.tutorials.count_documents(
            query, limit=SEARCH_TOTAL_CAP, maxTimeMS=SEARCH_MAX_TIME_MS
        )
        results = []
        if skip < total:
            cursor = (
                db.tutorials.find(query, projection)
                .sort(sort)
                .skip(skip)
                .limit(per_page)
                .max_time_ms(SEARCH_MAX_TIME_MS)
            )
            results = await cursor.to_list(length=per_page)
        series = (
            await find_series(db, q, category, tags, difficulty) if page == 1 else []
        )
    except ExecutionTimeout as exc:
        raise HTTPException(status_code=503, detail=BUSY) from exc
    finally:
        slots.release()

    for r in results:
        r["id"] = str(r.pop("_id"))

    response = {
        "data": results,
        # Page 1 only: up to SERIES_LIMIT published series (PRD SER-4).
        "series": series,
        "meta": {
            "total": total,
            # True when there are at least `total` matches, possibly more.
            "total_capped": total >= SEARCH_TOTAL_CAP,
            "page": page,
            "per_page": per_page,
        },
    }
    # An empty answer isn't kept: a tutorial published a moment later should
    # be found at once (the workflow check waits for exactly that).
    if total or series:
        results_cache.set(key, copy.deepcopy(response))
    return response
