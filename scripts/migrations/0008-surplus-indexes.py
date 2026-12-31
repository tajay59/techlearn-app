"""Remove the database indexes that others replace (DATA_SCHEMA C-4, C-5).

user-svc used to create indexes on other services' collections, some of them
twice over. Now each service creates its own, at start-up, and this removes what
is left: indexes that another one covers, and the two unique ones on `users`
that let only one account be without an address or a user name.

Run it from /opt/techlearn, first without --apply, which changes nothing:

    docker exec -i techlearn-user-svc python - < scripts/migrations/0008-surplus-indexes.py
    docker exec -i techlearn-user-svc python - --apply < scripts/migrations/0008-surplus-indexes.py

It removes an index only when the one that replaces it is there, so all services
must have started in this release first. No data changes. After a rollback the
previous release creates them again when it starts; run this again when you are
back. With --apply it records itself in `schema_migrations`.
"""

import argparse
import asyncio
import sys
from datetime import UTC, datetime

from pymongo import AsyncMongoClient
from pymongo.errors import OperationFailure

sys.path.insert(0, "/app")
from config import settings  # noqa: E402

NAME = "0008-surplus-indexes"
INDEX_NOT_FOUND = 27

# Collection, surplus index, and the index that does its work (None: nothing
# looks anything up this way).
SURPLUS = [
    ("users", "email_1", "email_unique"),
    ("users", "username_1", "username_unique"),
    ("tutorials", "status_1", "status_1_published_at_-1"),
    ("tutorials", "category_1", "status_1_category_1"),
    ("versions", "tutorial_id_1_type_1", "tutorial_id_1_version_number_-1"),
    ("assets", "uploaded_by_1", "assets_user_deleted_time"),
    ("assets", "asset_type_1", "assets_list_type_time"),
    ("assets", "uploaded_at_-1", "assets_list_time"),
    ("assets", "transcode_status_1", None),
    ("asset_refs", "asset_id_1", "asset_id_1_tutorial_id_1_block_id_1"),
    ("email_logs", "to_1", "to_any_case"),
]


async def migrate(db, apply: bool) -> list[tuple[str, str, str]]:
    """What became of each: (collection, index, "removed", "gone" or "kept")."""
    result = []
    for collection, surplus, replacement in SURPLUS:
        there = await db[collection].index_information()
        if surplus not in there:
            result.append((collection, surplus, "gone"))
        elif replacement is not None and replacement not in there:
            result.append((collection, surplus, "kept"))
        else:
            if apply:
                try:
                    await db[collection].drop_index(surplus)
                except OperationFailure as exc:
                    if exc.code != INDEX_NOT_FOUND:
                        raise
            result.append((collection, surplus, "removed"))
    if apply and not any(state == "kept" for *_, state in result):
        await db.schema_migrations.update_one(
            {"_id": NAME},
            {"$setOnInsert": {"applied_at": datetime.now(UTC)}},
            upsert=True,
        )
    return result


def report(result: list[tuple[str, str, str]], apply: bool) -> int:
    says = {
        "removed": "removed" if apply else "would remove",
        "gone": "not there",
        "kept": "KEPT: the index that replaces it isn't there yet",
    }
    for collection, index, state in result:
        print(f"{collection}.{index}: {says[state]}")
    kept = any(state == "kept" for *_, state in result)
    if kept:
        print("Start every service in this release, then run this again.")
    if not apply:
        print("Nothing changed. Run again with --apply to remove them.")
    elif not kept:
        print("Done.")
    return 1 if kept else 0


async def run(apply: bool) -> int:
    async with AsyncMongoClient(settings.mongo_uri) as client:
        return report(await migrate(client[settings.mongo_db_name], apply), apply)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument(
        "--apply", action="store_true", help="remove them (default: only say which)"
    )
    return asyncio.run(run(parser.parse_args(argv).apply))


if __name__ == "__main__":
    sys.exit(main())
