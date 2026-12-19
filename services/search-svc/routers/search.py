import asyncio
import copy
import json

from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo.errors import ExecutionTimeout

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


def cache_key(q: str, category: str | None, tags: str | None, difficulty: str | None,
              page: int, per_page: int) -> str:
    # $text matching ignores case, so the same words in another case share an entry.
    return json.dumps([q.strip().lower(), category, tags, difficulty, page, per_page])


@router.get("/search")
async def search(
    q: str = Query(default=""),
    category: str = Query(default=None),
    tags: str = Query(default=None),
    difficulty: str = Query(default=None),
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

    projection = {
        "slug": 1, "title": 1, "subtitle": 1, "description": 1,
        "category": 1, "tags": 1, "published_at": 1, "metadata.difficulty": 1,
    }
    if q:
        projection["score"] = {"$meta": "textScore"}

    skip = (page - 1) * per_page
    sort = [("score", {"$meta": "textScore"})] if q else [("published_at", -1)]

    slots = search_slots
    try:
        await asyncio.wait_for(slots.acquire(), SEARCH_QUEUE_SECONDS)
    except TimeoutError:
        raise HTTPException(status_code=503, detail=BUSY)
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
    except ExecutionTimeout:
        raise HTTPException(status_code=503, detail=BUSY)
    finally:
        slots.release()

    for r in results:
        r["id"] = str(r.pop("_id"))

    response = {
        "data": results,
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
    if total:
        results_cache.set(key, copy.deepcopy(response))
    return response
