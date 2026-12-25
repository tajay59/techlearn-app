"""In-memory stand-ins shared by the tests in this folder."""

import asyncio
from types import SimpleNamespace
from typing import Any


def _get(doc, path):
    for part in path.split("."):
        doc = doc.get(part) if isinstance(doc, dict) else None
    return doc


def _holds(value, condition):
    """Equality, or one of the operators the service uses. As in MongoDB, None
    also matches a missing field, and $lt never does."""
    if not isinstance(condition, dict):
        return value == condition
    checks = {
        "$ne": lambda want: value != want,
        "$in": lambda want: value in want,
        "$lt": lambda want: value is not None and value < want,
        "$elemMatch": lambda want: any(_matches(item, want) for item in value or []),
    }
    return all(checks[op](want) for op, want in condition.items())


def _matches(doc, filter):
    return all(_holds(_get(doc, path), condition) for path, condition in filter.items())


def find_by_address(docs, filter):
    """What `find` gives techlearn_common.emails: `email` whatever its capitals,
    and the rest of the filter as it is."""
    rest = {k: v for k, v in filter.items() if k != "email"}

    async def to_list(length=None):
        await asyncio.sleep(0)
        return [
            dict(d)
            for d in docs
            if d.get("email", "").lower() == filter["email"].lower()
            and _matches(d, rest)
        ]

    return SimpleNamespace(to_list=to_list)


class Collection:
    """Enough of a PyMongo async collection for the filters and updates here.
    Each call gives way once before it runs, as a round trip does, so callers in
    asyncio.gather interleave; each update itself is atomic, as in MongoDB."""

    def __init__(self, *docs):
        self.docs = list(docs)

    def _find(self, filter):
        return [d for d in self.docs if _matches(d, filter)]

    @staticmethod
    def _apply(doc, update, filter):
        for path, value in update.get("$set", {}).items():
            *parents, last = path.split(".")
            target = doc
            for i, part in enumerate(parents):
                if part == "$":  # the array element that $elemMatch found
                    wanted = filter[".".join(parents[:i])]["$elemMatch"]
                    target = next(item for item in target if _matches(item, wanted))
                else:
                    target = target[part]
            target[last] = value
        for key in update.get("$unset", {}):
            doc.pop(key, None)

    async def find_one(self, filter, projection=None):
        await asyncio.sleep(0)
        found = self._find(filter)
        return dict(found[0]) if found else None

    def find(self, filter, projection=None, collation=None):
        if collation:
            return find_by_address(self.docs, filter)

        async def to_list(length=None):
            await asyncio.sleep(0)
            return [dict(d) for d in self._find(filter)]

        return SimpleNamespace(to_list=to_list)

    async def insert_one(self, doc):
        await asyncio.sleep(0)
        self.docs.append(dict(doc))
        return SimpleNamespace(inserted_id=doc["_id"])

    async def find_one_and_update(
        self, filter, update, return_document=False, projection=None
    ):
        await asyncio.sleep(0)
        found = self._find(filter)
        if not found:
            return None
        before = dict(found[0])
        self._apply(found[0], update, filter)
        return dict(found[0]) if return_document else before

    async def update_one(self, filter, update):
        found = await self.find_one_and_update(filter, update)
        return SimpleNamespace(
            matched_count=int(found is not None), modified_count=int(found is not None)
        )

    async def update_many(self, filter, update):
        await asyncio.sleep(0)
        found = self._find(filter)
        for doc in found:
            self._apply(doc, update, filter)
        return SimpleNamespace(modified_count=len(found))


class Clock:
    """The time that the code under test sees; tests move it."""

    def __init__(self, now=1_800_000_000.0):
        self.now = now

    def time(self):
        return self.now


class Redis:
    """Enough of redis.asyncio, with expiry by a Clock. Values are strings, as
    with decode_responses."""

    def __init__(self, clock=None):
        self.clock = clock or Clock()
        self.data = {}  # key -> (value, expires at or None)

    def _live(self, key):
        value, until = self.data.get(key, (None, None))
        if until is not None and until <= self.clock.now:
            del self.data[key]
            return None
        return value

    async def get(self, key):
        await asyncio.sleep(0)
        return self._live(key)

    async def set(self, key, value, ex=None, nx=False):
        await asyncio.sleep(0)
        if nx and self._live(key) is not None:
            return None
        self.data[key] = (str(value), self.clock.now + ex if ex else None)
        return True

    async def setex(self, key, seconds, value):
        return await self.set(key, value, ex=seconds)

    async def incr(self, key):
        await asyncio.sleep(0)
        count = int(self._live(key) or 0) + 1
        self.data[key] = (str(count), self.data.get(key, (None, None))[1])
        return count

    async def expire(self, key, seconds):
        if self._live(key) is not None:
            self.data[key] = (self.data[key][0], self.clock.now + seconds)
        return True

    async def ttl(self, key):
        if self._live(key) is None:
            return -2
        until = self.data[key][1]
        return -1 if until is None else int(until - self.clock.now)

    async def delete(self, *keys):
        await asyncio.sleep(0)
        there = [k for k in keys if self._live(k) is not None]
        for key in there:
            del self.data[key]
        return len(there)

    def pipeline(self):
        redis, calls = self, []

        class Pipe:
            def incr(self, key):
                calls.append((redis.incr, key))

            def expire(self, key, seconds):
                calls.append((redis.expire, key, seconds))

            async def execute(self):
                return [await call(*args) for call, *args in calls]

        return Pipe()


def request(ip="203.0.113.7", user_agent="") -> Any:  # as much of a Request as is read
    return SimpleNamespace(
        headers={"X-Real-IP": ip, "user-agent": user_agent},
        client=SimpleNamespace(host="10.0.0.1"),
    )
