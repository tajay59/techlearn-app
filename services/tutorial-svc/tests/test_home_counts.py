"""The home page's counts (roadmap P1-25, load test report PSR-1 and PSR-4):
one bounded pass per figure, cached, and cleared when something is published."""

import asyncio
import json
from typing import Any

import pytest
from fastapi import HTTPException
from pymongo.errors import ExecutionTimeout

from utils import home_counts


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows

    async def to_list(self, length=None):
        return self.rows if length is None else self.rows[:length]


class FakeFind(FakeCursor):
    def sort(self, *a):
        return self

    def max_time_ms(self, ms):
        self.max_ms = ms
        return self


class FakeCollection:
    def __init__(self, aggregate_rows=None, count=0, find_rows=None, fail=False):
        self.aggregate_rows = aggregate_rows or []
        self.count = count
        self.find_rows = find_rows or []
        self.fail = fail
        self.calls = []

    async def aggregate(self, pipeline, **kwargs):
        self.calls.append(("aggregate", pipeline, kwargs))
        if self.fail:
            raise ExecutionTimeout("operation exceeded time limit")
        rows = self.aggregate_rows
        return FakeCursor(rows(pipeline) if callable(rows) else rows)

    async def count_documents(self, query, **kwargs):
        self.calls.append(("count", query, kwargs))
        return self.count

    def find(self, *a, **k):
        self.calls.append(("find", a, k))
        return FakeFind(self.find_rows)

    async def delete_many(self, *a, **k):
        self.calls.append(("delete_many", a, k))


class FakeDb:
    def __init__(self, **collections):
        for name, coll in collections.items():
            setattr(self, name, coll)


class FakeCache:
    def __init__(self):
        self.store = {}

    async def get(self, key):
        return self.store.get(key)

    async def setex(self, key, ttl, value):
        self.store[key] = value

    async def delete(self, *keys):
        for k in keys:
            self.store.pop(k, None)

    async def scan_iter(self, match=None, count=None):
        prefix = (match or "").rstrip("*")
        for k in list(self.store):
            if k.startswith(prefix):
                yield k


def run(coro):
    return asyncio.run(coro)


# --- track counts -----------------------------------------------------------


def test_counts_by_track_is_one_bounded_pass_by_id_then_name():
    rows = [
        {"_id": {"track": "a" * 24, "category": "Electronics"}, "n": 2},
        {
            "_id": {"track": "a" * 24, "category": "Old name"},
            "n": 1,
        },  # the ID wins over the name
        {"_id": {"category": "electronics"}, "n": 1},  # not migrated yet: by name
        {"_id": {"track": None, "category": "Électronique"}, "n": 5},
        {"_id": {"track": None, "category": ""}, "n": 9},  # no track at all
        {"_id": {"track": None, "category": None}, "n": 9},
    ]
    tutorials = FakeCollection(aggregate_rows=rows)
    counts = run(home_counts.published_counts_by_track(FakeDb(tutorials=tutorials)))
    assert counts.of({"_id": "a" * 24, "name": "Electronics"}) == 4
    assert (
        counts.of({"id": "a" * 24, "name": "ELECTRONICS"}) == 4
    )  # serialised tracks have "id"
    # Folded with str.lower(), as track names are: MongoDB's $toLower leaves "É" alone.
    assert counts.of({"_id": "c" * 24, "name": "Électronique"}) == 5
    assert counts.of({"_id": "d" * 24, "name": "Old name"}) == 0
    ((kind, pipeline, kwargs),) = tutorials.calls
    assert kind == "aggregate"
    assert pipeline[0]["$match"]["status"] == "published"
    assert pipeline[1]["$group"]["_id"] == {
        "track": "$track_id",
        "category": "$category",
    }
    assert kwargs["maxTimeMS"] == home_counts.HEAVY_QUERY_MS
    # No pattern matching: a track name is never used as a regular expression.
    assert "$regex" not in json.dumps(pipeline)


@pytest.mark.parametrize(
    "name,expected",
    [("Electronics", 3), ("ELECTRONICS", 3), ("IoT", 1), ("C++", 0), (".*", 0)],
)
def test_a_track_without_tutorials_by_id_matches_the_name_ignoring_case(name, expected):
    counts = home_counts.TrackCounts({}, {"electronics": 3, "iot": 1})
    assert counts.of({"_id": "e" * 24, "name": name}) == expected


def test_list_tracks_is_cached_and_counts_once():
    from routers.tracks import list_tracks

    tracks = FakeCollection(
        find_rows=[
            {
                "_id": "a" * 24,
                "name": "Electronics",
                "slug": "electronics",
                "color": "#fff",
                "description": "",
                "order": 1,
            },
            {
                "_id": "b" * 24,
                "name": "IoT",
                "slug": "iot",
                "color": "#000",
                "description": "",
                "order": 2,
            },
        ]
    )
    tutorials = FakeCollection(
        aggregate_rows=[
            {"_id": {"track": "b" * 24, "category": "IoT"}, "n": 2},
            {"_id": {"category": "electronics"}, "n": 3},
        ]
    )
    db, cache = FakeDb(tracks=tracks, tutorials=tutorials), FakeCache()

    first = run(list_tracks(db=db, cache=cache))
    assert [(t["name"], t["tutorial_count"]) for t in first] == [
        ("Electronics", 3),
        ("IoT", 2),
    ]
    assert len(tutorials.calls) == 1  # one aggregation for every track

    second = run(list_tracks(db=db, cache=cache))
    assert second == first
    assert len(tutorials.calls) == 1 and len(tracks.calls) == 1  # served from the cache


def test_list_tracks_timeout_is_503():
    from routers.tracks import list_tracks

    db = FakeDb(tracks=FakeCollection(), tutorials=FakeCollection(fail=True))
    with pytest.raises(HTTPException) as e:
        run(list_tracks(db=db, cache=FakeCache()))
    assert e.value.status_code == 503


# --- public stats -----------------------------------------------------------


def test_public_stats_counts_in_the_database_with_a_time_limit():
    def tutorial_rows(pipeline):
        return [{"n": 4}]  # distinct authors

    def progress_rows(pipeline):
        group = pipeline[1]["$group"]
        return (
            [{"n": 7}]
            if group["_id"] == "$user_id"
            else [{"_id": None, "total": 3 * 3600 + 1000}]
        )

    tutorials = FakeCollection(aggregate_rows=tutorial_rows, count=12)
    progress = FakeCollection(aggregate_rows=progress_rows)
    stats = run(
        home_counts.public_stats(FakeDb(tutorials=tutorials, progress=progress))
    )
    assert stats == {
        "tutorial_count": 12,
        "active_learners": 7,
        "reading_hours": 3,
        "author_count": 4,
    }
    for coll in (tutorials, progress):
        for _, _, kwargs in coll.calls:
            assert kwargs["maxTimeMS"] == home_counts.HEAVY_QUERY_MS
    # Distinct values are counted with $group and $count, never loaded as a list,
    # and documents without the field aren't counted as one more (as with distinct).
    assert all(c[0] != "distinct" for c in tutorials.calls + progress.calls)
    authors = next(c for c in tutorials.calls if c[0] == "aggregate")
    assert authors[1][0]["$match"]["author_id"] == {"$ne": None}


def test_public_stats_with_no_records():
    tutorials = FakeCollection(aggregate_rows=[], count=0)
    progress = FakeCollection(aggregate_rows=[])
    stats = run(
        home_counts.public_stats(FakeDb(tutorials=tutorials, progress=progress))
    )
    assert stats == {
        "tutorial_count": 0,
        "active_learners": 0,
        "reading_hours": 0,
        "author_count": 0,
    }


def test_public_stats_endpoint_is_cached():
    from routers.tutorials import public_stats

    tutorials = FakeCollection(aggregate_rows=[{"n": 1}], count=2)
    progress = FakeCollection(aggregate_rows=[])
    db, cache = FakeDb(tutorials=tutorials, progress=progress), FakeCache()
    first = run(public_stats(db=db, cache=cache))
    calls = len(tutorials.calls)
    assert run(public_stats(db=db, cache=cache)) == first
    assert len(tutorials.calls) == calls


# --- clearing -----------------------------------------------------------------


def test_publishing_clears_the_home_page_caches():
    from routers.tutorials import invalidate_published_cache

    cache: Any = FakeCache()
    cache.store = {
        home_counts.TRACKS_CACHE_KEY: "[]",
        home_counts.PUBLIC_STATS_CACHE_KEY: "{}",
        "tutorials:published:abc": "[]",
        "unrelated": "x",
    }
    run(invalidate_published_cache(cache))
    assert cache.store == {"unrelated": "x"}


def test_an_unreachable_cache_is_a_miss_not_an_error():
    class DownCache:
        async def get(self, key):
            raise ConnectionError

        async def setex(self, *a):
            raise ConnectionError

        async def delete(self, *a):
            raise ConnectionError

    assert run(home_counts.cache_get(DownCache(), "k")) is None
    run(home_counts.cache_set(DownCache(), "k", {"a": 1}))
    run(home_counts.cache_delete(DownCache(), "k"))


# --- changes that clear the caches -------------------------------------------


class FakeWrites(FakeCollection):
    def __init__(self, doc=None, **kw):
        super().__init__(**kw)
        self.doc = doc

    async def find_one_and_update(self, *a, **k):
        self.calls.append(("find_one_and_update", a, k))
        return dict(self.doc) if self.doc else None

    async def find_one_and_delete(self, *a, **k):
        self.calls.append(("find_one_and_delete", a, k))
        return dict(self.doc) if self.doc else None


def test_a_track_update_clears_the_list_even_if_counting_times_out():
    from models.tutorial import TrackUpdate
    from routers.tracks import update_track

    track = {
        "_id": "a" * 24,
        "name": "Electronics",
        "slug": "electronics",
        "color": "#fff",
        "description": "",
        "order": 1,
    }
    db = FakeDb(tracks=FakeWrites(doc=track), tutorials=FakeCollection(fail=True))
    cache = FakeCache()
    cache.store = {home_counts.TRACKS_CACHE_KEY: "[]"}
    result = run(
        update_track(
            track_id="a" * 24,
            body=TrackUpdate(name="Electronics"),
            current_user=("u1", "admin"),
            db=db,
            cache=cache,
        )
    )
    assert (
        result["name"] == "Electronics" and "tutorial_count" not in result
    )  # saved; no count
    assert cache.store == {}


@pytest.mark.parametrize("status,cleared", [("published", True), ("draft", False)])
def test_deleting_a_published_tutorial_clears_the_home_page_caches(status, cleared):
    from routers.tutorials import delete_tutorial

    cache = FakeCache()
    cache.store = {
        home_counts.TRACKS_CACHE_KEY: "[]",
        home_counts.PUBLIC_STATS_CACHE_KEY: "{}",
    }
    db = FakeDb(
        tutorials=FakeWrites(doc={"_id": "b" * 24, "status": status}),
        versions=FakeCollection(),
        progress=FakeCollection(),
        notifications=FakeCollection(),
    )
    run(
        delete_tutorial(
            tutorial_id="b" * 24,
            current_user=("u1", "admin"),
            db=db,
            cache=cache,
            redis=FakeCache(),
        )
    )
    assert (cache.store == {}) is cleared


def test_a_failed_cleanup_still_clears_the_home_page_caches():
    from routers.tutorials import delete_tutorial

    class Failing(FakeCollection):
        async def delete_many(self, *a, **k):
            raise ConnectionError

    cache = FakeCache()
    cache.store = {
        home_counts.TRACKS_CACHE_KEY: "[]",
        home_counts.PUBLIC_STATS_CACHE_KEY: "{}",
    }
    db = FakeDb(
        tutorials=FakeWrites(doc={"_id": "b" * 24, "status": "published"}),
        versions=Failing(),
        progress=FakeCollection(),
        notifications=FakeCollection(),
    )
    run(
        delete_tutorial(
            tutorial_id="b" * 24,
            current_user=("u1", "admin"),
            db=db,
            cache=cache,
            redis=FakeCache(),
        )
    )
    assert cache.store == {}


def test_deleting_a_missing_tutorial_is_404():
    from routers.tutorials import delete_tutorial

    with pytest.raises(HTTPException) as e:
        run(
            delete_tutorial(
                tutorial_id="b" * 24,
                current_user=("u1", "admin"),
                db=FakeDb(tutorials=FakeWrites(doc=None)),
                cache=FakeCache(),
            )
        )
    assert e.value.status_code == 404
