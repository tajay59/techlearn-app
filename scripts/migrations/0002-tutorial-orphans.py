"""Remove what deleted tutorials left behind (DATA_SCHEMA 13.4, D-5).

Deleting a tutorial used to remove only the tutorial: its versions, readers'
progress and poll votes, the notifications about it and the list of files picked for it
(`asset_refs`) stayed, pointing at nothing. Deleting one now removes them too;
this removes those that earlier deletions left.

Run it after deploying the release that brings it, from /opt/techlearn:

    docker exec -i techlearn-tutorial-svc python - < scripts/migrations/0002-tutorial-orphans.py
    docker exec -i techlearn-tutorial-svc python - --apply < scripts/migrations/0002-tutorial-orphans.py

Without --apply it only prints what it would remove. It can be run again at
any time and removes only what is left: run it again whenever tutorial-svc
logs `tutorial_cleanup_failed`, and once after the release that added
`asset_refs` to it. A
tutorial's editing lock is not its business: a lock left behind expires by
itself (LOCK_TTL in services/tutorial-svc/routers/locks.py). Each tutorial is
looked up again just before its documents are removed, so a tutorial created
while this runs keeps its own. With --apply it records itself in
`schema_migrations`.
"""

import argparse
import sys
from datetime import UTC, datetime

from bson import ObjectId
from pymongo import MongoClient

sys.path.insert(0, "/app")
from config import settings  # noqa: E402

NAME = "0002-tutorial-orphans"
# The collections whose documents each belong to one tutorial, by `tutorial_id`.
COLLECTIONS = ("versions", "progress", "notifications", "asset_refs", "poll_votes")


def _forms(value) -> list:
    """The ID as an ObjectId and as a string, as documents may hold either."""
    text = str(value)
    return [ObjectId(text), text] if ObjectId.is_valid(text) else [value]


def _tutorial_exists(db, value) -> bool:
    text = str(value)
    return (
        ObjectId.is_valid(text)
        and db.tutorials.count_documents({"_id": ObjectId(text)}, limit=1) > 0
    )


def remove_orphans(db, apply: bool) -> dict[str, tuple[int, int]]:
    """For each collection: (documents of deleted tutorials, those tutorials)."""
    known = {str(t["_id"]) for t in db.tutorials.find({}, {"_id": 1})}
    found: dict[str, tuple[int, int]] = {}
    for name in COLLECTIONS:
        documents = tutorials = 0
        # Documents without a tutorial (most notifications) are left alone.
        for value in db[name].distinct(
            "tutorial_id", {"tutorial_id": {"$nin": [None, ""]}}
        ):
            if str(value) in known or _tutorial_exists(db, value):
                continue
            match = {"tutorial_id": {"$in": _forms(value)}}
            if apply:
                count = db[name].delete_many(match).deleted_count
            else:
                count = db[name].count_documents(match)
            if count:
                documents += count
                tutorials += 1
        found[name] = (documents, tutorials)
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument(
        "--apply", action="store_true", help="remove them (default: only count them)"
    )
    args = parser.parse_args(argv)
    with MongoClient(settings.mongo_uri) as client:
        db = client[settings.mongo_db_name]
        found = remove_orphans(db, args.apply)
        if args.apply:
            db.schema_migrations.update_one(
                {"_id": NAME},
                {"$setOnInsert": {"applied_at": datetime.now(UTC)}},
                upsert=True,
            )

    act = "removed" if args.apply else "would remove"
    for name, (documents, tutorials) in found.items():
        print(f"  {name:14} {act} {documents:4d}, of {tutorials} deleted tutorial(s)")
    if not any(documents for documents, _ in found.values()):
        print("  Nothing belongs to a deleted tutorial.")

    if args.apply:
        print("Done.")
    else:
        print("Nothing changed. Run again with --apply to remove them.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
