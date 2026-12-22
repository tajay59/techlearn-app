"""Tutorials are linked to their track by ID (DATA_SCHEMA decision C-2): a
renamed track keeps its tutorials, and a deleted one lets them go."""

import asyncio

from bson import ObjectId

from models.tutorial import TrackUpdate
from routers import tracks as routes

TRACK_ID = ObjectId()


class Result:
    def __init__(self, deleted=1):
        self.deleted_count = deleted


class FakeTracks:
    def __init__(self, track):
        self.track = track

    async def find_one_and_update(self, query, update, return_document):
        assert query == {"_id": TRACK_ID}
        before = dict(self.track)
        self.track.update(update["$set"])
        return before if return_document is False else dict(self.track)

    async def delete_one(self, query):
        return Result(1 if query == {"_id": TRACK_ID} else 0)


class FakeTutorials:
    def __init__(self):
        self.updates = []

    async def update_many(self, query, update):
        self.updates.append((query, update))

    def aggregate(self, *a, **k):  # the count after a change
        async def run():
            class Cursor:
                async def to_list(self, length=None):
                    return []

            return Cursor()

        return run()


class FakeDb:
    def __init__(self):
        self.tracks = FakeTracks(
            {
                "_id": TRACK_ID,
                "name": "IoT",
                "slug": "iot",
                "color": "#133250",
                "description": "",
                "order": 2,
            }
        )
        self.tutorials = FakeTutorials()
        self.series = FakeTutorials()


class FakeCache:
    def __init__(self):
        self.deleted = []

    async def scan_iter(self, match=None, count=None):
        yield "tutorials:published:x"

    async def delete(self, *keys):
        self.deleted += keys


def update(db, cache, **body):
    return asyncio.run(
        routes.update_track(
            str(TRACK_ID), TrackUpdate(**body), ("u", "admin"), db, cache
        )
    )


def test_renaming_a_track_renames_its_tutorials_and_clears_the_lists():
    db, cache = FakeDb(), FakeCache()
    result = update(db, cache, name="Internet of Things")
    assert result["name"] == "Internet of Things"
    ((query, change),) = db.tutorials.updates
    # Linked by ID, or not linked yet but filed under the old name.
    assert query == {
        "$or": [{"track_id": TRACK_ID}, {"track_id": None, "category": "IoT"}]
    }
    assert change == {"$set": {"category": "Internet of Things", "track_id": TRACK_ID}}
    assert "tutorials:published:x" in cache.deleted and "tracks:list" in cache.deleted
    # Published series carry the track's name for search (SER-4).
    assert db.series.updates == [
        (
            {"listing.track_id": TRACK_ID},
            {"$set": {"listing.category": "Internet of Things"}},
        )
    ]


def test_changing_only_the_description_leaves_the_tutorials_alone():
    db, cache = FakeDb(), FakeCache()
    update(db, cache, description="Devices that talk")
    assert db.tutorials.updates == []
    assert "tutorials:published:x" not in cache.deleted


def test_deleting_a_track_unlinks_its_tutorials():
    db = FakeDb()
    asyncio.run(routes.delete_track(str(TRACK_ID), ("u", "admin"), db, FakeCache()))
    assert db.tutorials.updates == [
        ({"track_id": TRACK_ID}, {"$set": {"track_id": None}})
    ]
    assert db.series.updates == [
        (
            {"listing.track_id": TRACK_ID},
            {"$set": {"listing.track_id": None, "listing.category": None}},
        )
    ]
