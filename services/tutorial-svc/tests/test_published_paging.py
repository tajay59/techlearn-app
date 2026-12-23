"""The published list's pages, taken together, hold every tutorial once, even
when many were published in the same instant (a seed or a bulk import)."""

import asyncio
import random
from datetime import UTC, datetime

from bson import ObjectId

from routers.tutorials import list_published
from techlearn_common.paging import Paging

SAME_INSTANT = datetime(2026, 12, 21, 1, 51, 51, tzinfo=UTC)


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows

    async def to_list(self, length=None):
        return self.rows


class FakeTutorials:
    """Runs the $facet's sort, skip and limit as MongoDB may: documents that
    tie on every sort key come back in a different order each time."""

    def __init__(self, docs):
        self.docs = docs
        self.random = random.Random(7)

    async def aggregate(self, pipeline, **kwargs):
        facet = next(stage["$facet"] for stage in pipeline if "$facet" in stage)
        rows = [dict(d) for d in self.docs]
        self.random.shuffle(rows)
        for stage in facet["items"]:
            ((op, arg),) = stage.items()
            if op == "$sort":
                for key, direction in reversed(list(arg.items())):
                    rows.sort(key=lambda d: d[key], reverse=direction == -1)
            elif op == "$skip":
                rows = rows[arg:]
            elif op == "$limit":
                rows = rows[:arg]
        return FakeCursor([{"items": rows, "meta": [{"total": len(self.docs)}]}])


class FakeDb:
    def __init__(self, tutorials):
        self.tutorials = tutorials


class NoCache:
    async def get(self, key):
        return None

    async def setex(self, key, ttl, value):
        pass


def test_pages_together_hold_every_tutorial_once():
    docs = [
        {"_id": ObjectId(), "slug": f"t{i}", "published_at": SAME_INSTANT}
        for i in range(21)
    ]
    db = FakeDb(FakeTutorials(docs))

    async def all_pages():
        first = await list_published(
            category=None, tags=None, paging=Paging(1, 6), db=db, redis=NoCache()
        )
        rest = [
            await list_published(
                category=None, tags=None, paging=Paging(n, 6), db=db, redis=NoCache()
            )
            for n in range(2, first["meta"]["pages"] + 1)
        ]
        return [first, *rest]

    pages = asyncio.run(all_pages())
    slugs = [t["slug"] for page in pages for t in page["data"]]
    assert len(pages) == 4
    assert len(slugs) == pages[0]["meta"]["total"] == 21
    assert set(slugs) == {d["slug"] for d in docs}
