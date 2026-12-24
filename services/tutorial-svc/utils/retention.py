# pyright: strict
"""Which saved versions are kept (DATA_SCHEMA 13.2, decision D-1).

A version that was given a name, put under review, approved or published is
kept for ever. Of the others, each tutorial and each series keeps its 50
newest, which always include the working draft.

`pinned_by` holds why a version is kept. The workflow pins a version before it
points at it, and pinning fails when the version is gone; the nightly run
deletes only what has no pin at the moment of the delete. So the two can't
cross, though there is no transaction.

Only versions with `pins_tracked` can be deleted: those saved since the pins
exist. What happened to older ones was never written down, so nothing touches
them until scripts/migrations/0004-version-pins.py has worked out their pins.
"""

import asyncio
from collections.abc import Collection, Iterable
from datetime import UTC, datetime, timedelta
from typing import Literal

import structlog
from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from db.mongodb import get_db
from techlearn_common.mongo import Database, Document
from techlearn_common.narrow import is_dict

log = structlog.get_logger()

Pin = Literal["label", "review", "approved", "published"]

KEPT = 50  # newest versions without a pin, per tutorial and per series

# Each collection of versions: whose they are, and by which field.
OWNERS = {
    "versions": ("tutorials", "tutorial_id"),
    "series_versions": ("series", "series_id"),
}

_POINTERS: dict[Pin, tuple[str, ...]] = {
    "review": ("workflow", "review_version_id"),
    "approved": ("workflow", "approved_version_id"),
    "published": ("published_version_id",),
}

_JOB = "version-retention"
# After the night's backup (scripts/backup/), which has what goes once more.
_HOUR = 4  # UTC
_LOOK_EVERY = 600  # seconds
_BATCH = 1000


def new_pins(label: str | None) -> Document:
    """The fields a version is saved with."""
    pins: list[Pin] = ["label"] if label else []
    return {"pinned_by": pins, "pins_tracked": True}


async def pin(db: Database, versions: str, version_id: object, reason: Pin) -> bool:
    """Keep the version for ever. False when it is gone. Before the workflow
    points at it, never after: see above."""
    result = await db[versions].update_one(
        {"_id": version_id}, {"$addToSet": {"pinned_by": reason}}
    )
    return result.matched_count > 0


def surplus(
    versions: Iterable[Document], pinned: Collection[object] = ()
) -> list[Document]:
    """Of one tutorial's or series' versions, those the rule doesn't keep.
    `pinned`: IDs to count as pinned, whatever the documents say."""
    loose = [
        v
        for v in versions
        if not v.get("pinned_by") and not v.get("label") and v["_id"] not in pinned
    ]
    loose.sort(key=lambda v: (v.get("version_number") or 0, v["_id"]), reverse=True)
    return loose[KEPT:]


async def current_pins(db: Database, versions: str) -> dict[Pin, set[ObjectId]]:
    """The versions that a tutorial or series points at now, by the reason."""
    owners, _ = OWNERS[versions]
    found: dict[Pin, set[ObjectId]] = {reason: set() for reason in _POINTERS}
    fields = {".".join(path): 1 for path in _POINTERS.values()}
    async for owner in db[owners].find({}, fields):
        for reason, path in _POINTERS.items():
            value: object = owner
            for key in path:
                # A new tutorial may have no workflow yet, or null.
                value = value.get(key) if is_dict(value) else None
            if ObjectId.is_valid(str(value)):
                found[reason].add(ObjectId(str(value)))
    return found


async def add_pins(
    db: Database, versions: str, reason: Pin, ids: Iterable[ObjectId]
) -> int:
    """Pin these versions too. How many weren't pinned for this reason yet."""
    wanted, added = list(ids), 0
    for start in range(0, len(wanted), _BATCH):
        result = await db[versions].update_many(
            {
                "_id": {"$in": wanted[start : start + _BATCH]},
                "pinned_by": {"$ne": reason},
            },
            {"$addToSet": {"pinned_by": reason}},
        )
        added += result.modified_count
    return added


async def crowded(db: Database, versions: str) -> list[object]:
    """The tutorials or series with more versions than are kept without a pin."""
    _, field = OWNERS[versions]
    groups = await db[versions].aggregate(
        [
            {"$sort": {field: 1}},  # so that it reads an index, not the page trees
            {"$group": {"_id": f"${field}", "count": {"$sum": 1}}},
            {"$match": {"count": {"$gt": KEPT}}},
        ]
    )
    return [group["_id"] async for group in groups]


async def rule_fields(db: Database, versions: str, owner: object) -> list[Document]:
    """One tutorial's or series' versions, with only what the rule looks at."""
    _, field = OWNERS[versions]
    fields = {"version_number": 1, "label": 1, "pinned_by": 1, "pins_tracked": 1}
    return await db[versions].find({field: owner}, fields).to_list()


async def prune(db: Database) -> dict[str, int]:
    """Delete, for good, the versions the rule doesn't keep. How many, by
    collection."""
    deleted: dict[str, int] = {}
    for versions in OWNERS:
        # What is pointed at has its pin already, unless the previous release
        # ran for a while after a rollback: it moves the pointers without one.
        for reason, ids in (await current_pins(db, versions)).items():
            await add_pins(db, versions, reason, ids)
        deleted[versions] = 0
        for owner in await crowded(db, versions):
            going = [
                v["_id"]
                for v in surplus(await rule_fields(db, versions, owner))
                if v.get("pins_tracked") is True
            ]
            if not going:
                continue
            # The conditions again: one may have been pinned since it was read.
            result = await db[versions].delete_many(
                {
                    "_id": {"$in": going},
                    "pins_tracked": True,
                    "pinned_by": [],
                    "label": {"$in": [None, ""]},
                }
            )
            deleted[versions] += result.deleted_count
    return deleted


def _next_night(now: datetime) -> datetime:
    night = now.replace(hour=_HOUR, minute=0, second=0, microsecond=0)
    return night if night > now else night + timedelta(days=1)


async def claim_night(db: Database, now: datetime) -> bool:
    """Whether the caller is the one that does tonight's run. Every worker asks;
    MongoDB lets one through, because taking the night moves the date on. A run
    that fails or is cut short is not repeated: the next night does its work."""
    try:
        await db.scheduled_jobs.update_one(
            {"_id": _JOB},
            {"$setOnInsert": {"next_run_at": _next_night(now)}},
            upsert=True,
        )
    except DuplicateKeyError:
        pass  # another worker made it at the same moment
    taken = await db.scheduled_jobs.find_one_and_update(
        {"_id": _JOB, "next_run_at": {"$lte": now}},
        {"$set": {"next_run_at": _next_night(now), "last_started_at": now}},
        return_document=ReturnDocument.AFTER,
    )
    return taken is not None


async def run_if_due(db: Database, now: datetime) -> bool:
    if not await claim_night(db, now):
        return False
    deleted = await prune(db)
    await db.scheduled_jobs.update_one(
        {"_id": _JOB},
        {"$set": {"last_finished_at": datetime.now(UTC), "last_result": deleted}},
    )
    log.info("versions_pruned", **deleted)
    return True


async def _every_night() -> None:
    while True:
        try:
            await run_if_due(get_db(), datetime.now(UTC))
        except Exception:
            log.exception("version_retention_failed")
        await asyncio.sleep(_LOOK_EVERY)


_task: asyncio.Task[None] | None = None


async def start() -> None:
    global _task
    _task = asyncio.create_task(_every_night())


async def stop() -> None:
    if _task:
        _task.cancel()
        await asyncio.gather(_task, return_exceptions=True)
