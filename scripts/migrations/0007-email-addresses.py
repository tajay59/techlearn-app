"""Store every account's e-mail address in small letters (DATA_SCHEMA C-3).

Since this release `Ann@example.org` and `ann@example.org` are one address:
accounts are stored in small letters, and signing in, signing up and inviting
ignore capitals. This changes the addresses stored before, and those in the
record of sent e-mails, so that an account's record is found when it is deleted.

First it looks for clashes: two accounts whose addresses differ only in
capitals. While there is one it changes nothing, and says which accounts they
are. Delete or keep them as an admin, under Users, then run it again.

Run it from /opt/techlearn, first without --apply, which changes nothing:

    docker exec -i techlearn-user-svc python - < scripts/migrations/0007-email-addresses.py
    docker exec -i techlearn-user-svc python - --apply < scripts/migrations/0007-email-addresses.py

The services find an address whatever its capitals, whether this has run or not.
The previous release compares capitals too. So after a rollback, someone whose
address this changed must type it in small letters to sign in. The capitals are
not kept anywhere, so only a backup brings them back.

It can be run again at any time, after an interruption or after a rollback too.
With --apply it records itself in `schema_migrations`.
"""

import argparse
import asyncio
import sys
from datetime import UTC, datetime

from pymongo import AsyncMongoClient, UpdateOne

sys.path.insert(0, "/app")
from config import settings  # noqa: E402
from techlearn_common.emails import normalise  # noqa: E402

NAME = "0007-email-addresses"
FIELDS = {"users": "email", "email_logs": "to"}


async def find_clashes(db) -> list[list[dict]]:
    """The accounts that share an address but for its capitals, together."""
    accounts: dict[str, list[dict]] = {}
    async for user in db.users.find(
        {"email": {"$type": "string"}},
        {"email": 1, "username": 1, "role": 1, "last_login": 1},
    ).sort("_id", 1):
        accounts.setdefault(normalise(user["email"]), []).append(user)
    return [users for users in accounts.values() if len(users) > 1]


async def migrate(db, apply: bool) -> dict:
    clashes = await find_clashes(db)
    if clashes:
        return {"clashes": clashes, "changed": {}}
    changed = {}
    for collection, field in FIELDS.items():
        updates = [
            UpdateOne(
                {"_id": doc["_id"], field: doc[field]},
                {"$set": {field: normalise(doc[field])}},
            )
            async for doc in db[collection].find(
                {field: {"$type": "string"}}, {field: 1}
            )
            if doc[field] != normalise(doc[field])
        ]
        changed[collection] = len(updates)
        if apply and updates:
            await db[collection].bulk_write(updates, ordered=False)
    if apply:
        await db.schema_migrations.update_one(
            {"_id": NAME},
            {"$setOnInsert": {"applied_at": datetime.now(UTC)}},
            upsert=True,
        )
    return {"clashes": [], "changed": changed}


def report(result: dict, apply: bool) -> None:
    for users in result["clashes"]:
        print("Accounts with the same address but for its capitals:")
        for user in users:
            seen = user.get("last_login")
            seen = f"signed in {seen:%Y-%m-%d}" if seen else "never signed in"
            print(
                f"  {user['email']}  {user.get('username')}, {user.get('role')}, {seen}"
            )
    if result["clashes"]:
        print("Nothing changed. Delete all but one of each, then run this again.")
        return
    for collection, count in result["changed"].items():
        print(f"{collection}: {'' if apply else 'would '}change {count}")
    print(
        "Done." if apply else "Nothing changed. Run again with --apply to change them."
    )


async def run(apply: bool) -> int:
    async with AsyncMongoClient(settings.mongo_uri) as client:
        result = await migrate(client[settings.mongo_db_name], apply)
    report(result, apply)
    return 1 if result["clashes"] else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument(
        "--apply", action="store_true", help="change them (default: only count)"
    )
    return asyncio.run(run(parser.parse_args(argv).apply))


if __name__ == "__main__":
    sys.exit(main())
