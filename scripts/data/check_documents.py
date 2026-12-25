"""List the documents that don't fit their collection's schema
(techlearn_common.schemas, DATA_SCHEMA decision D-8). It only reads.

MongoDB lets such documents through in this release, and only warns about them
in its log. A later release refuses writes that don't fit, so run this before
that release, and mend what it lists.

Run it from /opt/techlearn, in the container of any service:

    docker exec -i techlearn-tutorial-svc python - < scripts/data/check_documents.py

For each document it prints the `_id` and the names of the fields that have a
wrong value or are missing, never a value. It ends with exit code 1 if there is
any. `--limit` is how many it prints of each collection (20).
"""

import argparse
import asyncio
import sys

from pymongo import AsyncMongoClient

sys.path.insert(0, "/app")
from config import settings  # noqa: E402
from techlearn_common.schemas import COLLECTIONS, misfits, misfits_count  # noqa: E402


async def check(db, limit: int) -> int:
    """Prints the misfits and returns how many there are."""
    total = 0
    present = set(await db.list_collection_names())
    for name in sorted(present & set(COLLECTIONS)):
        count = await misfits_count(db, name)
        total += count
        print(f"{name}: {count or 'no'} document{'' if count == 1 else 's'} to mend")
        for found in await misfits(db, name, limit) if count else []:
            parts = [
                f"{k} {', '.join(found[k])}" for k in ("wrong", "missing") if found[k]
            ]
            print(f"  {found['_id']}: {'; '.join(parts)}")
        if count > limit:
            print(f"  and {count - limit} more")
    unknown = {n for n in present - set(COLLECTIONS) if not n.startswith("system.")}
    if unknown:
        print(f"without a schema: {', '.join(sorted(unknown))}")
    return total


async def run(limit: int) -> int:
    async with AsyncMongoClient(settings.mongo_uri) as client:
        return await check(client[settings.mongo_db_name], limit)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--limit", type=int, default=20)
    total = asyncio.run(run(parser.parse_args(argv).limit))
    print(f"{total} to mend." if total else "Every document fits.")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
