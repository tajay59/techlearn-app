"""Store who wrote and reviewed a tutorial or series as a reference, not text.

A tutorial's `author_id`, and `submitted_by`, `approved_by` and the like in the
`workflow` of tutorials and series, name a user. So does `updated_by` of the
list of simulation sites. They were stored as text; since
this release they are stored as the ObjectId that the user's own `_id` is
(DATA_SCHEMA 3.2, C-1). This converts the older ones. The services read both
forms, so it can run at any time, and so does the previous release: a rollback
needs nothing undone.

Other references stay text for one more release, because the previous one reads
them only that way: `versions.created_by`, `assets.uploaded_by` and
`deleted_by`, `notifications.user_id` and `tutorial_id`, `sessions.user_id` and
`platform_settings.updated_by`.

Run it from /opt/techlearn, first without --apply, which only counts:

    docker exec -i techlearn-tutorial-svc python - < scripts/migrations/0006-author-references.py
    docker exec -i techlearn-tutorial-svc python - --apply < scripts/migrations/0006-author-references.py

It can be run again at any time, after an interruption or after a rollback too:
it changes only what is still text. Text that isn't an ID is left alone and
listed. Nothing is lost: the same ID is stored another way. With --apply it
records itself in `schema_migrations`.
"""

import argparse
import asyncio
import sys
from datetime import UTC, datetime

from bson import ObjectId
from pymongo import AsyncMongoClient, UpdateOne

sys.path.insert(0, "/app")
from config import settings  # noqa: E402

NAME = "0006-author-references"
STEPS = [
    "submitted_by",
    "changes_requested_by",
    "approved_by",
    "published_by",
    "pushed_live_by",
    "archived_by",
    "unarchived_by",
]
FIELDS = {
    "tutorials": ["author_id", *(f"workflow.{step}" for step in STEPS)],
    "series": ["author_id", *(f"workflow.{step}" for step in STEPS)],
    "simulation_sites": ["updated_by"],
}


def _value(doc: dict, path: str):
    for part in path.split("."):
        doc = doc.get(part) if isinstance(doc, dict) else None
    return doc


async def migrate(db, apply: bool) -> dict[str, dict]:
    result = {}
    for collection, fields in FIELDS.items():
        counts: dict[str, int] = {}
        strange: list[tuple] = []
        updates = []
        query = {"$or": [{field: {"$type": "string"}} for field in fields]}
        async for doc in db[collection].find(query, dict.fromkeys(fields, 1)):
            for field in fields:
                value = _value(doc, field)
                if not isinstance(value, str):
                    continue
                if not ObjectId.is_valid(value):
                    strange.append((str(doc["_id"]), field, value))
                    continue
                counts[field] = counts.get(field, 0) + 1
                # Only if it still says this: someone may be working on it.
                updates.append(
                    UpdateOne(
                        {"_id": doc["_id"], field: value},
                        {"$set": {field: ObjectId(value)}},
                    )
                )
        if apply and updates:
            await db[collection].bulk_write(updates, ordered=False)
        result[collection] = {"fields": counts, "strange": strange}
    if apply:
        await db.schema_migrations.update_one(
            {"_id": NAME},
            {"$setOnInsert": {"applied_at": datetime.now(UTC)}},
            upsert=True,
        )
    return result


def report(result: dict[str, dict], apply: bool) -> None:
    for collection, found in result.items():
        if not found["fields"]:
            print(f"{collection}: nothing to convert")
        for field, count in found["fields"].items():
            print(f"{collection}.{field}: {'' if apply else 'would '}convert {count}")
        for _id, field, value in found["strange"]:
            print(f"  left alone, not an ID: {field} {value!r} of {_id}")
    print(
        "Done." if apply else "Nothing changed. Run again with --apply to convert them."
    )


async def run(apply: bool) -> None:
    async with AsyncMongoClient(settings.mongo_uri) as client:
        report(await migrate(client[settings.mongo_db_name], apply), apply)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument(
        "--apply", action="store_true", help="convert them (default: only count)"
    )
    asyncio.run(run(parser.parse_args(argv).apply))
    return 0


if __name__ == "__main__":
    sys.exit(main())
