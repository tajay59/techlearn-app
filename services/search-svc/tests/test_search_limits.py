"""Search's limits (roadmap P1-25, load test report PSR-3): a capped total, a
time limit, and a short cache of result pages."""

import asyncio

import pytest
from fastapi import HTTPException
from pymongo.errors import ExecutionTimeout, OperationFailure

from routers import search as search_module
from routers.search import SEARCH_MAX_TIME_MS, SEARCH_TOTAL_CAP, cache_key, search
from utils.ttl_cache import TTLCache


class FakeFind:
    def __init__(self, coll, rows):
        self.coll, self.rows = coll, rows

    def sort(self, s):
        return self

    def skip(self, n):
        self.coll.skipped = n
        return self

    def limit(self, n):
        return self

    def max_time_ms(self, ms):
        self.coll.find_max_ms = ms
        return self

    async def to_list(self, length=None):
        if self.coll.fail_find:
            raise ExecutionTimeout("operation exceeded time limit")
        return [dict(r) for r in self.rows]


class FakeTutorials:
    def __init__(self, matches=3, fail_count=False, fail_find=False):
        self.matches = matches
        self.fail_count, self.fail_find = fail_count, fail_find
        self.count_kwargs = None
        self.finds = 0

    async def count_documents(self, query, **kwargs):
        self.count_kwargs = kwargs
        if self.fail_count:
            raise ExecutionTimeout("operation exceeded time limit")
        return min(self.matches, kwargs.get("limit") or self.matches)

    def find(self, query, projection):
        self.finds += 1
        return FakeFind(self, [{"_id": "x1", "title": "A"}])


class FakeSeriesFind:
    def __init__(self, coll):
        self.coll = coll

    def sort(self, s):
        return self

    def limit(self, n):
        return self

    def max_time_ms(self, ms):
        return self

    async def to_list(self, length=None):
        if self.coll.error:
            raise self.coll.error
        return [dict(r) for r in self.coll.rows]


class FakeSeries:
    """Published series, as tutorial-svc keeps them (Data Schema 5.20)."""

    def __init__(self, rows=(), error=None):
        self.rows, self.error, self.queries = list(rows), error, []

    def find(self, query, projection):
        self.queries.append(query)
        return FakeSeriesFind(self)


class FakeDb:
    def __init__(self, tutorials, series=None):
        self.tutorials = tutorials
        self.series = series or FakeSeries()


def run_search(db, q="sensor", page=1, per_page=20):
    return asyncio.run(
        search(
            q=q,
            category=None,
            tags=None,
            difficulty=None,
            page=page,
            per_page=per_page,
            db=db,
        )
    )


@pytest.fixture(autouse=True)
def empty_cache():
    search_module.results_cache.clear()
    yield
    search_module.results_cache.clear()


def test_total_stops_counting_at_the_cap_with_a_time_limit():
    tutorials = FakeTutorials(matches=50_000)
    r = run_search(FakeDb(tutorials))
    assert tutorials.count_kwargs == {
        "limit": SEARCH_TOTAL_CAP,
        "maxTimeMS": SEARCH_MAX_TIME_MS,
    }
    assert tutorials.find_max_ms == SEARCH_MAX_TIME_MS
    assert r["meta"]["total"] == SEARCH_TOTAL_CAP and r["meta"]["total_capped"] is True


def test_a_small_total_is_exact():
    r = run_search(FakeDb(FakeTutorials(matches=3)))
    assert r["meta"]["total"] == 3 and r["meta"]["total_capped"] is False
    assert r["data"] == [{"title": "A", "id": "x1"}]


AVR = {
    "_id": "s1",
    "slug": "avr-basics",
    "published_at": None,
    "listing": {
        "title": "AVR Basics",
        "summary": "Learn",
        "category": "Microcontrollers",
        "difficulty": "beginner",
        "tutorial_count": 7,
        "tutorial_ids": ["t1"],
    },
}


def test_tc_ser_13_series_come_with_the_first_page_of_results():
    """TC-SER-13: matching published series, by text, track and difficulty (PRD SER-4)."""
    series = FakeSeries([AVR])
    r = asyncio.run(
        search(
            q="avr",
            category="Microcontrollers",
            tags=None,
            difficulty="beginner",
            page=1,
            per_page=20,
            db=FakeDb(FakeTutorials(matches=0), series),
        )
    )
    assert [s["slug"] for s in r["series"]] == ["avr-basics"] and r["series"][0][
        "tutorial_count"
    ] == 7
    assert "tutorial_ids" not in r["series"][0]
    assert series.queries == [
        {
            "status": "published",
            "$text": {"$search": "avr"},
            "listing.category": "Microcontrollers",
            "listing.difficulty": "beginner",
        }
    ]


def test_no_series_on_later_pages_or_with_a_tag_filter():
    series = FakeSeries([AVR])
    r = run_search(FakeDb(FakeTutorials(matches=50), series), page=2)
    assert r["series"] == []
    r = asyncio.run(
        search(
            q="avr",
            category=None,
            tags="i2c",
            difficulty=None,
            page=1,
            per_page=20,
            db=FakeDb(FakeTutorials(), series),
        )
    )
    assert r["series"] == [] and series.queries == []


def test_search_works_before_the_series_text_index_exists():
    series = FakeSeries(
        error=OperationFailure("text index required for $text query", code=27)
    )
    r = run_search(FakeDb(FakeTutorials(matches=3), series))
    assert r["series"] == [] and r["meta"]["total"] == 3


def test_a_slow_series_query_is_503_too():
    series = FakeSeries(error=ExecutionTimeout("operation exceeded time limit"))
    with pytest.raises(HTTPException) as e:
        run_search(FakeDb(FakeTutorials(matches=3), series))
    assert e.value.status_code == 503


def test_pages_beyond_the_matches_skip_the_query():
    tutorials = FakeTutorials(matches=50_000)
    r = run_search(FakeDb(tutorials), page=SEARCH_TOTAL_CAP // 20 + 1)
    assert r["data"] == [] and tutorials.finds == 0


@pytest.mark.parametrize("fail", ["count", "find"])
def test_a_search_that_runs_too_long_is_503(fail):
    tutorials = FakeTutorials(fail_count=fail == "count", fail_find=fail == "find")
    with pytest.raises(HTTPException) as e:
        run_search(FakeDb(tutorials))
    assert e.value.status_code == 503


def test_result_pages_are_cached_and_not_shared_by_reference():
    tutorials = FakeTutorials(matches=3)
    first = run_search(FakeDb(tutorials), q="Sensor ")
    first["data"].clear()  # a caller changing its copy doesn't change the cache
    second = run_search(FakeDb(tutorials), q="sensor")
    assert tutorials.finds == 1
    assert second["data"] == [{"title": "A", "id": "x1"}]


def test_cache_keys_differ_by_filter_and_page():
    base = cache_key("q", None, None, None, 1, 20)
    assert cache_key(" Q ", None, None, None, 1, 20) == base
    assert cache_key("q", "iot", None, None, 1, 20) != base
    assert cache_key("q", None, None, None, 2, 20) != base


# --- the cache itself ---------------------------------------------------------


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def test_entries_expire():
    clock = Clock()
    c = TTLCache(maxsize=10, ttl=60, clock=clock)
    c.set("a", 1)
    clock.now = 59.9
    assert c.get("a") == 1
    clock.now = 60
    assert c.get("a") is None and len(c) == 0


def test_least_recently_used_goes_first():
    c = TTLCache(maxsize=2, ttl=60, clock=Clock())
    c.set("a", 1)
    c.set("b", 2)
    c.get("a")
    c.set("c", 3)
    assert c.get("b") is None and c.get("a") == 1 and c.get("c") == 3


class SlowTutorials(FakeTutorials):
    """count_documents waits on an event, so searches overlap."""

    def __init__(self, release):
        super().__init__()
        self.release = release
        self.running = 0
        self.most_at_once = 0

    async def count_documents(self, query, **kwargs):
        self.running += 1
        self.most_at_once = max(self.most_at_once, self.running)
        await self.release.wait()
        self.running -= 1
        return 3


def test_only_one_uncached_search_queries_mongodb_at_a_time(monkeypatch):
    async def scenario():
        monkeypatch.setattr(
            search_module,
            "search_slots",
            asyncio.Semaphore(search_module.SEARCH_CONCURRENCY),
        )
        release = asyncio.Event()
        tutorials = SlowTutorials(release)
        db = FakeDb(tutorials)
        tasks = [
            asyncio.create_task(
                search(
                    q=f"word{i}",
                    category=None,
                    tags=None,
                    difficulty=None,
                    page=1,
                    per_page=20,
                    db=db,
                )
            )
            for i in range(3)
        ]
        await asyncio.sleep(0.05)
        assert tutorials.most_at_once == 1
        release.set()
        results = await asyncio.gather(*tasks)
        assert all(r["meta"]["total"] == 3 for r in results)
        assert tutorials.most_at_once == 1

    asyncio.run(scenario())


def test_a_search_that_cannot_start_in_time_gets_503_and_frees_nothing(monkeypatch):
    async def scenario():
        slots = asyncio.Semaphore(1)
        monkeypatch.setattr(search_module, "search_slots", slots)
        monkeypatch.setattr(search_module, "SEARCH_QUEUE_SECONDS", 0.05)
        await slots.acquire()  # another search holds the only slot
        with pytest.raises(HTTPException) as e:
            await search(
                q="sensor",
                category=None,
                tags=None,
                difficulty=None,
                page=1,
                per_page=20,
                db=FakeDb(FakeTutorials()),
            )
        assert e.value.status_code == 503
        assert slots.locked()  # the waiting search didn't release the other's slot
        slots.release()

    asyncio.run(scenario())


def test_the_slot_is_freed_when_mongodb_times_out(monkeypatch):
    async def scenario():
        slots = asyncio.Semaphore(1)
        monkeypatch.setattr(search_module, "search_slots", slots)
        with pytest.raises(HTTPException):
            await search(
                q="sensor",
                category=None,
                tags=None,
                difficulty=None,
                page=1,
                per_page=20,
                db=FakeDb(FakeTutorials(fail_count=True)),
            )
        assert not slots.locked()

    asyncio.run(scenario())


def test_searches_queued_behind_the_same_search_use_its_answer(monkeypatch):
    async def scenario():
        monkeypatch.setattr(search_module, "search_slots", asyncio.Semaphore(1))
        release = asyncio.Event()
        tutorials = SlowTutorials(release)
        calls = []
        original = tutorials.count_documents

        async def counted(query, **kwargs):
            calls.append(query)
            return await original(query, **kwargs)

        tutorials.count_documents = counted
        db = FakeDb(tutorials)
        tasks = [
            asyncio.create_task(
                search(
                    q="sensor",
                    category=None,
                    tags=None,
                    difficulty=None,
                    page=1,
                    per_page=20,
                    db=db,
                )
            )
            for _ in range(3)
        ]
        await asyncio.sleep(0.05)
        release.set()
        results = await asyncio.gather(*tasks)
        assert len(calls) == 1  # one query to MongoDB for three identical searches
        assert results[0] == results[1] == results[2]

    asyncio.run(scenario())


def test_an_empty_answer_is_not_kept():
    class Counting(FakeTutorials):
        counts = 0

        async def count_documents(self, query, **kwargs):
            Counting.counts += 1
            return await super().count_documents(query, **kwargs)

    tutorials = Counting(matches=0)
    run_search(FakeDb(tutorials), q="modbus")
    run_search(FakeDb(tutorials), q="modbus")
    assert (
        Counting.counts == 2
    )  # asked again: a tutorial published meanwhile is found at once
    assert len(search_module.results_cache) == 0


def test_results_carry_the_difficulty():
    captured = {}

    class Capture(FakeTutorials):
        def find(self, query, projection):
            captured.update(projection)
            return super().find(query, projection)

    run_search(FakeDb(Capture()))
    assert captured.get("metadata.difficulty") == 1
