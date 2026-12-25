"""Remove the fields that nothing uses from older records (DATA_SCHEMA, DATA-16).

- `tutorials.current_version_id`: never read; a seed script wrote it.
- `versions.diff_summary`: empty, but for a restored version, whose label says
  the same.
- `assets.embed_url`: always empty. `assets.public_url`: now worked out each
  time it is asked for, because the stored one went stale with the CDN address.
- `users.preferences`: always empty.
- `mqtt_brokers.bridge_enabled`: a box to tick that did nothing.

Run it from /opt/techlearn, first without --apply, which only counts:

    docker exec -i techlearn-tutorial-svc python - < scripts/migrations/0009-leftover-fields.py
    docker exec -i techlearn-tutorial-svc python - --apply < scripts/migrations/0009-leftover-fields.py

The previous release does without them too, but writes them again on new
records: run this again when you are back from a rollback. Only a backup brings
the removed values back. With --apply it records itself in `schema_migrations`.
"""

import argparse
import asyncio
import sys
from datetime import UTC, datetime

from pymongo import AsyncMongoClient

sys.path.insert(0, "/app")
from config import settings  # noqa: E402

NAME = "0009-leftover-fields"
LEFTOVERS = [
    ("tutorials", "current_version_id"),
    ("versions", "diff_summary"),
    ("assets", "embed_url"),
    ("assets", "public_url"),
    ("users", "preferences"),
    ("mqtt_brokers", "bridge_enabled"),
]


async def migrate(db, apply: bool) -> dict[tuple[str, str], int]:
    result = {}
    for collection, field in LEFTOVERS:
        having = {field: {"$exists": True}}
        if apply:
            done = await db[collection].update_many(having, {"$unset": {field: ""}})
            result[collection, field] = done.modified_count
        else:
            result[collection, field] = await db[collection].count_documents(having)
    if apply:
        await db.schema_migrations.update_one(
            {"_id": NAME},
            {"$setOnInsert": {"applied_at": datetime.now(UTC)}},
            upsert=True,
        )
    return result


def report(result: dict[tuple[str, str], int], apply: bool) -> None:
    for (collection, field), count in result.items():
        act = "removed from" if apply else "would remove from"
        print(f"{collection}.{field}: {act} {count}")
    print(
        "Done." if apply else "Nothing changed. Run again with --apply to remove them."
    )


async def run(apply: bool) -> None:
    async with AsyncMongoClient(settings.mongo_uri) as client:
        report(await migrate(client[settings.mongo_db_name], apply), apply)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument(
        "--apply", action="store_true", help="remove them (default: only count)"
    )
    asyncio.run(run(parser.parse_args(argv).apply))
    return 0


if __name__ == "__main__":
    sys.exit(main())
