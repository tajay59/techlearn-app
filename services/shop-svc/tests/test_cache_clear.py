"""Product changes clear the shop's caches and finish (API-1, TAD RISK-39).

The clearing loop waited for SCAN's cursor to equal b"0", but redis-py returns
the int 0, so it never ended and every product change hung for 60 seconds."""

import asyncio

import pytest

from routers.products import (
    CACHE_CLEAR_BATCH,
    CATEGORIES_CACHE_KEY,
    WAREHOUSE_CACHE_KEY,
    _invalidate_list_caches,
)


class FakeRedis:
    """Answers SCAN as redis-py does: an int cursor, 0 when the scan is done.
    Each call yields to the event loop, as a real one does, so a loop that
    never ends still lets asyncio.wait_for time it out."""

    def __init__(self, keys, page=2, fail_unlink=False):
        self.keys = dict.fromkeys(keys)
        self.page = page
        self.fail_unlink = fail_unlink
        self.scans = 0
        self.unlinks: list[int] = []

    async def scan(self, cursor=0, match=None, count=None):
        await asyncio.sleep(0)
        self.scans += 1
        prefix = (match or "*").rstrip("*")
        matching = [k for k in self.keys if k.startswith(prefix)]
        start = int(cursor)
        end = start + self.page
        return (end if end < len(matching) else 0), matching[start:end]

    async def scan_iter(self, match=None, count=None):
        # redis-py's own loop: stop when the cursor is the int 0. A snapshot of
        # the keys, as SCAN returns keys present at the start even if deleted.
        snapshot = FakeRedis(list(self.keys), self.page)
        cursor = "0"
        while cursor != 0:
            cursor, data = await snapshot.scan(cursor=cursor, match=match, count=count)
            self.scans += 1
            for d in data:
                yield d

    async def unlink(self, *keys):
        await asyncio.sleep(0)
        if self.fail_unlink:
            raise ConnectionError
        self.unlinks.append(len(keys))
        for k in keys:
            self.keys.pop(k, None)


def clear(redis, timeout=2):
    asyncio.run(asyncio.wait_for(_invalidate_list_caches(redis), timeout=timeout))


def test_a_product_change_clears_the_caches_and_finishes():
    keys = [f"shop:products:{i}" for i in range(5)] + [
        CATEGORIES_CACHE_KEY,
        WAREHOUSE_CACHE_KEY,
        "other",
    ]
    redis = FakeRedis(keys)
    clear(redis)
    assert list(redis.keys) == ["other"]
    assert redis.scans == 3  # five keys, two a page


def test_nothing_cached_still_finishes():
    redis = FakeRedis([])
    clear(redis)
    assert redis.scans == 1


def test_many_pages_are_removed_in_batches():
    keys = [f"shop:products:{i}" for i in range(CACHE_CLEAR_BATCH * 2 + 7)]
    redis = FakeRedis(keys, page=100)
    clear(redis)
    assert not redis.keys
    assert redis.unlinks == [
        2,
        CACHE_CLEAR_BATCH,
        CACHE_CLEAR_BATCH,
        7,
    ]  # the counters, then the pages


def test_an_unreachable_cache_doesnt_fail_the_change():
    class DownRedis:
        async def scan_iter(self, **kw):
            raise ConnectionError
            yield  # an async generator

        async def unlink(self, *keys):
            raise ConnectionError

    clear(DownRedis())


def test_a_failed_removal_doesnt_fail_the_change():
    redis = FakeRedis(["shop:products:1", CATEGORIES_CACHE_KEY], fail_unlink=True)
    clear(redis)
    assert redis.scans >= 1  # the scan still ran after the counters failed


def test_the_counters_are_cleared_even_if_the_scan_fails():
    class ScanFails(FakeRedis):
        async def scan_iter(self, **kw):
            raise ConnectionError
            yield

    redis = ScanFails([CATEGORIES_CACHE_KEY, WAREHOUSE_CACHE_KEY, "shop:products:1"])
    clear(redis)
    assert list(redis.keys) == ["shop:products:1"]


def test_the_old_loop_would_fail_this_test_quickly():
    """The fake must let a loop that never ends time out; otherwise the tests
    above would hang instead of failing if the old loop came back."""

    async def old_loop(redis):
        cursor = "0"
        while cursor != b"0":
            cursor, _ = await redis.scan(
                cursor=cursor, match="shop:products:*", count=100
            )

    with pytest.raises(TimeoutError):
        asyncio.run(
            asyncio.wait_for(old_loop(FakeRedis(["shop:products:1"])), timeout=0.2)
        )
