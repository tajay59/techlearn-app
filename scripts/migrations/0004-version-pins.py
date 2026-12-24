"""Decide which of the versions saved so far are kept (DATA_SCHEMA 13.2, D-1).

A version that was given a name, put under review, approved or published is
kept for ever; of the others, each tutorial and each series keeps its 50
newest, and the rest go every night. The nightly run leaves every version
alone that was saved before it existed, until this has worked out which of
them are kept for ever. So without this, nothing old is ever deleted.

Run it from /opt/techlearn, first without --apply. That changes nothing, and
says what the next night would delete, by tutorial:

    docker exec -i techlearn-tutorial-svc python - < scripts/migrations/0004-version-pins.py
    docker exec -i techlearn-tutorial-svc python - --apply < scripts/migrations/0004-version-pins.py

What it can't know: a version that was reviewed or published before the audit
log existed, and replaced by a newer one since, looks like any other save. If
it has no name and isn't among the 50 newest, it goes. What is under review,
approved or published now always stays.

With --apply it only marks versions, and deletes nothing itself: the next night
does, at 04:00 UTC, after the backup. That can't be undone. It can be run again
at any time; a run that was stopped part way has released nothing for deletion
that isn't fully worked out. It records itself in `schema_migrations`.
"""

import argparse
import asyncio
import sys
from datetime import UTC, datetime

from bson import ObjectId
from pymongo import AsyncMongoClient

sys.path.insert(0, "/app")
from config import settings  # noqa: E402
from utils import retention  # noqa: E402

NAME = "0004-version-pins"
# What the audit log says happened to a version, and the pin it earned.
RECORDED = {
    "submit": "review",
    "approve": "approved",
    "publish": "published",
    "push_live": "published",
}
KINDS = {"versions": "tutorial", "series_versions": "series"}


async def find_pins(db, versions: str) -> dict[str, set]:
    """Every version known to be kept for ever, by the reason."""
    pins: dict[str, set] = {"label": set()}
    pins.update(await retention.current_pins(db, versions))
    async for version in db[versions].find({"label": {"$nin": [None, ""]}}, {"_id": 1}):
        pins["label"].add(version["_id"])
    actions = {f"{KINDS[versions]}.{step}": pin for step, pin in RECORDED.items()}
    async for entry in db.audit_log.find(
        {"action": {"$in": list(actions)}}, {"action": 1, "details.version_id": 1}
    ):
        version_id = str((entry.get("details") or {}).get("version_id"))
        if ObjectId.is_valid(version_id):
            pins[actions[entry["action"]]].add(ObjectId(version_id))
    return pins


async def _title(db, versions: str, owner) -> str:
    kind, _ = retention.OWNERS[versions]
    found = await db[kind].find_one({"_id": owner}, {"title": 1, "slug": 1})
    return (found or {}).get("title") or (found or {}).get("slug") or "deleted"


async def first_night(db, versions: str, pins: dict[str, set]) -> list[tuple]:
    """What the next night deletes once this is applied: for each tutorial or
    series (title, ID, versions that go, of how many, of them without this)."""
    pinned = set().union(*pins.values())
    going = []
    for owner in await retention.crowded(db, versions):
        docs = await retention.rule_fields(db, versions, owner)
        surplus = retention.surplus(docs, pinned)
        if surplus:
            title = await _title(db, versions, owner)
            already = sum(v.get("pins_tracked") is True for v in surplus)
            going.append((title, str(owner), len(surplus), len(docs), already))
    return going


async def apply_pins(db, versions: str, pins: dict[str, set]) -> None:
    for reason, ids in pins.items():
        await retention.add_pins(db, versions, reason, ids)
    await db[versions].update_many(
        {"pinned_by": {"$exists": False}}, {"$set": {"pinned_by": []}}
    )
    # Last: from here on the nightly run may delete what has no pin.
    await db[versions].update_many(
        {"pins_tracked": {"$ne": True}}, {"$set": {"pins_tracked": True}}
    )


async def migrate(db, apply: bool) -> dict[str, dict]:
    result = {}
    for versions in retention.OWNERS:
        pins = await find_pins(db, versions)
        result[versions] = {
            "total": await db[versions].count_documents({}),
            "waiting": await db[versions].count_documents(
                {"pins_tracked": {"$ne": True}}
            ),
            "pins": {
                reason: await db[versions].count_documents({"_id": {"$in": list(ids)}})
                for reason, ids in pins.items()
            },
            "going": await first_night(db, versions, pins),
        }
        if apply:
            await apply_pins(db, versions, pins)
    if apply:
        await db.schema_migrations.update_one(
            {"_id": NAME},
            {"$setOnInsert": {"applied_at": datetime.now(UTC)}},
            upsert=True,
        )
    return result


def report(result: dict[str, dict], apply: bool) -> None:
    for versions, found in result.items():
        kind = KINDS[versions]
        kept = ", ".join(f"{count} {pin}" for pin, count in found["pins"].items())
        print(f"{versions}: {found['total']}, of which {found['waiting']} from before")
        print(f"  kept for ever: {kept} (one version can count more than once)")
        for title, owner, going, total, already in found["going"]:
            note = f" ({already} of them also without --apply)" if already else ""
            print(f"  {kind} {title!r} ({owner}): {going} of {total} go{note}")
        going = sum(row[2] for row in found["going"])
        print(f"  the next night {'deletes' if apply else 'would delete'}: {going}")
    if apply:
        print("Done. Nothing is deleted yet: the nightly run does that.")
    else:
        print("Nothing changed. Run again with --apply to mark them.")


async def run(apply: bool) -> None:
    async with AsyncMongoClient(settings.mongo_uri) as client:
        report(await migrate(client[settings.mongo_db_name], apply), apply)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument(
        "--apply", action="store_true", help="mark them (default: only count)"
    )
    asyncio.run(run(parser.parse_args(argv).apply))
    return 0


if __name__ == "__main__":
    sys.exit(main())
