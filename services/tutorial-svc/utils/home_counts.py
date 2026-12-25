"""The home page's counts: tracks' tutorial counts and the public stats bar
(roadmap P1-25, load test report PSR-1 and PSR-4).

Each used to scan every tutorial or progress record on every request: six
case-insensitive pattern counts for the tracks, a `distinct` that loaded every
author and learner ID into memory for the stats. Now each is one pass over an
index (`db/indexes.py` in user-svc: tutorials {status, track_id, category}
and {status, author_id}, progress {last_accessed, user_id, time_spent_seconds}),
bounded by HEAVY_QUERY_MS, and the results are cached in redis-cache.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

TRACKS_CACHE_KEY = "tracks:list"
PUBLIC_STATS_CACHE_KEY = "tutorials:public_stats"
HOME_CACHE_TTL = 300  # seconds; publishing and track changes clear them sooner

# Longest a home-page query may run before MongoDB stops it (maxTimeMS).
HEAVY_QUERY_MS = 5000


async def cache_get(cache, key: str):
    """A cache that can't be read is a miss, not an error (TAD section 13.2)."""
    try:
        return await cache.get(key)
    except Exception:
        return None


async def cache_set(cache, key: str, value) -> None:
    try:
        await cache.setex(key, HOME_CACHE_TTL, json.dumps(value))
    except Exception:
        pass


async def cache_delete(cache, *keys: str) -> None:
    try:
        await cache.delete(*keys)
    except Exception:
        pass


class TrackCounts:
    """Published tutorials per track: by the track's ID, and by name for
    tutorials that don't have an ID yet (decision C-2; until the migration
    `scripts/migrations/0001-tutorial-track-id.py` has run, and for older
    free-text categories)."""

    def __init__(self, by_id: dict[str, int], by_name: dict[str, int]):
        self.by_id, self.by_name = by_id, by_name

    def of(self, track: dict) -> int:
        track_id = str(track.get("_id") or track.get("id") or "")
        return self.by_id.get(track_id, 0) + self.by_name.get(track["name"].lower(), 0)


async def published_counts_by_track(db) -> TrackCounts:
    """One pass over the {status, track_id, category} index, instead of one
    pattern count per track. A tutorial with a track ID counts for that track
    only. One without counts for the track whose name its category has,
    ignoring case: folded here with str.lower(), because MongoDB's $toLower
    folds ASCII only, so "Électronique" wouldn't have matched its own track."""
    cursor = await db.tutorials.aggregate(
        [
            {"$match": {"status": "published"}},
            {
                "$group": {
                    "_id": {"track": "$track_id", "category": "$category"},
                    "n": {"$sum": 1},
                }
            },
        ],
        maxTimeMS=HEAVY_QUERY_MS,
    )
    by_id: dict[str, int] = {}
    by_name: dict[str, int] = {}
    for row in await cursor.to_list(length=None):
        key, n = row["_id"], row["n"]
        if key.get("track"):
            k = str(key["track"])
            by_id[k] = by_id.get(k, 0) + n
        elif isinstance(key.get("category"), str) and key["category"]:
            k = key["category"].lower()
            by_name[k] = by_name.get(k, 0) + n
    return TrackCounts(by_id, by_name)


async def _count_distinct(collection, match: dict, field: str) -> int:
    """How many distinct values of field the matching documents hold, counted
    in the database instead of loading them all (as `distinct` did). Documents
    without the field don't count, as with `distinct`."""
    cursor = await collection.aggregate(
        [
            {"$match": {**match, field: {"$ne": None}}},
            # As text: an ID may be stored either way (Data Schema 3.2).
            {"$group": {"_id": {"$toString": f"${field}"}}},
            {"$count": "n"},
        ],
        maxTimeMS=HEAVY_QUERY_MS,
    )
    rows = await cursor.to_list(length=1)
    return rows[0]["n"] if rows else 0


async def public_stats(db, now: datetime | None = None) -> dict[str, int]:
    now = now or datetime.now(UTC)
    week_ago = now - timedelta(days=7)
    month_ago = now - timedelta(days=30)

    published = {"status": "published"}
    tutorial_count = await db.tutorials.count_documents(
        published, maxTimeMS=HEAVY_QUERY_MS
    )
    author_count = await _count_distinct(db.tutorials, published, "author_id")
    active_learners = await _count_distinct(
        db.progress, {"last_accessed": {"$gte": week_ago}}, "user_id"
    )

    cursor = await db.progress.aggregate(
        [
            {"$match": {"last_accessed": {"$gte": month_ago}}},
            {"$group": {"_id": None, "total": {"$sum": "$time_spent_seconds"}}},
        ],
        maxTimeMS=HEAVY_QUERY_MS,
    )
    rows = await cursor.to_list(length=1)
    seconds = (rows[0].get("total") or 0) if rows else 0

    return {
        "tutorial_count": tutorial_count,
        "active_learners": active_learners,
        "reading_hours": int(round(seconds / 3600)),
        "author_count": author_count,
    }
