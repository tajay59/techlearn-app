"""In-memory stand-ins shared by the tests in this folder."""
import asyncio
from types import SimpleNamespace


class Collection:
    """Enough of a PyMongo async collection for equality filters and $set/$unset.
    Each call gives way once before it runs, as a round trip does, so callers in
    asyncio.gather interleave; each update itself is atomic, as in MongoDB."""

    def __init__(self, *docs):
        self.docs = list(docs)

    def _find(self, filter):
        return [d for d in self.docs if all(d.get(k) == v for k, v in filter.items())]

    @staticmethod
    def _apply(doc, update):
        doc.update(update.get("$set", {}))
        for key in update.get("$unset", {}):
            doc.pop(key, None)

    async def find_one(self, filter, projection=None):
        await asyncio.sleep(0)
        found = self._find(filter)
        return dict(found[0]) if found else None

    async def insert_one(self, doc):
        await asyncio.sleep(0)
        self.docs.append(dict(doc))
        return SimpleNamespace(inserted_id=doc["_id"])

    async def find_one_and_update(self, filter, update, return_document=False, projection=None):
        await asyncio.sleep(0)
        found = self._find(filter)
        if not found:
            return None
        before = dict(found[0])
        self._apply(found[0], update)
        return dict(found[0]) if return_document else before

    async def update_one(self, filter, update):
        found = await self.find_one_and_update(filter, update)
        return SimpleNamespace(matched_count=int(found is not None), modified_count=int(found is not None))

    async def update_many(self, filter, update):
        await asyncio.sleep(0)
        found = self._find(filter)
        for doc in found:
            self._apply(doc, update)
        return SimpleNamespace(modified_count=len(found))


def request(ip="203.0.113.7", user_agent=""):
    return SimpleNamespace(headers={"X-Real-IP": ip, "user-agent": user_agent}, client=SimpleNamespace(host="10.0.0.1"))
