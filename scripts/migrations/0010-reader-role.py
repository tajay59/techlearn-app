"""Give older readers' accounts the role `viewer` (PRD ACC-9).

Everyone who signed up used to get the role `student`, which allowed the same
as `viewer`. There is now one reader role, `viewer`. The services take
`student` for `viewer`, so this can run at any time, and nobody is signed out
or notices. The previous release knows `viewer` too, so a rollback needs
nothing undone, but it gives new accounts `student`: run this again when you
are back.

Run it from /opt/techlearn, first without --apply, which only counts:

    docker exec -i techlearn-user-svc python - < scripts/migrations/0010-reader-role.py
    docker exec -i techlearn-user-svc python - --apply < scripts/migrations/0010-reader-role.py

It can be run again at any time, after an interruption too. Which accounts were
`student` and which `viewer` can't be told afterwards, except from a backup.
With --apply it records itself in `schema_migrations`.
"""

import argparse
import asyncio
import sys
from datetime import UTC, datetime

from pymongo import AsyncMongoClient

sys.path.insert(0, "/app")
from config import settings  # noqa: E402

NAME = "0010-reader-role"
OLD, NEW = {"role": "student"}, {"role": "viewer"}


async def migrate(db, apply: bool) -> int:
    if not apply:
        return await db.users.count_documents(OLD)
    changed = (await db.users.update_many(OLD, {"$set": NEW})).modified_count
    await db.schema_migrations.update_one(
        {"_id": NAME},
        {"$setOnInsert": {"applied_at": datetime.now(UTC)}},
        upsert=True,
    )
    return changed


async def run(apply: bool) -> None:
    async with AsyncMongoClient(settings.mongo_uri) as client:
        count = await migrate(client[settings.mongo_db_name], apply)
    if apply:
        print(f"{count} accounts changed from student to viewer.\nDone.")
    else:
        print(f"Would change {count} accounts from student to viewer.")
        print("Nothing changed. Run again with --apply to change them.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument(
        "--apply", action="store_true", help="change them (default: only count)"
    )
    asyncio.run(run(parser.parse_args(argv).apply))
    return 0


if __name__ == "__main__":
    sys.exit(main())
