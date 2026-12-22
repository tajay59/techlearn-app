"""Link each tutorial to its track by ID (DATA_SCHEMA decision C-2, migration 5).

A tutorial's `category` holds its track's name. Since 0.4.0 tutorials also
carry `track_id`, so renaming a track no longer breaks the link. This fills
`track_id` on tutorials that don't have one yet: those whose category matches
a track's name, ignoring case and spaces at either end. A category that
matches no track is older free text and is left as it is.

Run once after deploying 0.4.0, and after scripts/data/home_tracks_2026_12.py
(which renames and retires tracks). Inside the tutorial-svc container:

    docker exec -i techlearn-tutorial-svc python - < scripts/migrations/0001-tutorial-track-id.py
    docker exec -i techlearn-tutorial-svc python - --apply < scripts/migrations/0001-tutorial-track-id.py

Without --apply it only prints what it would do. Running it again changes
nothing more. The counts are right before and after it runs: a tutorial without
an ID counts for the track that has its name. With --apply it records itself in
`schema_migrations` and clears the cached track list.
"""

import argparse
import sys
from collections import Counter
from datetime import UTC, datetime

from pymongo import MongoClient

sys.path.insert(0, "/app")
from config import settings  # noqa: E402
from utils.home_counts import TRACKS_CACHE_KEY  # noqa: E402

NAME = "0001-tutorial-track-id"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--apply",
        action="store_true",
        help="make the changes (default: only show them)",
    )
    args = parser.parse_args()
    db = MongoClient(settings.mongo_uri)[settings.mongo_db_name]

    tracks = {t["name"].strip().lower(): t for t in db.tracks.find({}, {"name": 1})}
    linked: Counter = Counter()
    unmatched: Counter = Counter()
    for tut in db.tutorials.find({"track_id": None}, {"category": 1}):
        name = (tut.get("category") or "").strip()
        if not name:
            continue
        track = tracks.get(name.lower())
        if not track:
            unmatched[name] += 1
            continue
        linked[track["name"]] += 1
        if args.apply:
            db.tutorials.update_one(
                {"_id": tut["_id"], "track_id": None},
                {"$set": {"track_id": track["_id"], "category": track["name"]}},
            )

    act = "" if args.apply else "would "
    for name, n in sorted(linked.items()):
        print(f"  {act}link     {n:3d} to {name}")
    for name, n in sorted(unmatched.items()):
        print(f"  keep     {n:3d} with {name!r}: no track has that name")
    if not linked:
        print("  Every tutorial filed under a track already has its ID.")

    if args.apply:
        db.schema_migrations.update_one(
            {"_id": NAME},
            {"$setOnInsert": {"applied_at": datetime.now(UTC)}},
            upsert=True,
        )
        try:
            import redis

            redis.Redis.from_url(settings.redis_cache_url or settings.redis_url).delete(
                TRACKS_CACHE_KEY
            )
        except Exception as e:  # the cached list expires within five minutes anyway
            print(
                f"  The cached track list wasn't cleared ({e}); it expires within five minutes."
            )
        print("Done.")
    else:
        print("Nothing changed. Run again with --apply to make these changes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
