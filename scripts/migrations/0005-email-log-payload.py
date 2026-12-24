"""Remove the content of old e-mail records (DATA_SCHEMA 5.16, D-4).

`email_logs` keeps the type, the recipient and the outcome of each e-mail.
Records written before 2026-12-16 also hold the whole event, in `payload`. This
removes that field and leaves the rest of the record, which expires after 90
days like every other.

Run it from /opt/techlearn, first without --apply:

    docker exec -i techlearn-notif-svc python - < scripts/migrations/0005-email-log-payload.py
    docker exec -i techlearn-notif-svc python - --apply < scripts/migrations/0005-email-log-payload.py

Without --apply it only counts them. It can be run again at any time. With
--apply it records itself in `schema_migrations`.
"""

import argparse
import sys
from datetime import UTC, datetime

from pymongo import MongoClient

sys.path.insert(0, "/app")
from config import settings  # noqa: E402

NAME = "0005-email-log-payload"
OLD = {"payload": {"$exists": True}}


def remove_payloads(db, apply: bool) -> int:
    if not apply:
        return db.email_logs.count_documents(OLD)
    count = db.email_logs.update_many(OLD, {"$unset": {"payload": ""}}).modified_count
    db.schema_migrations.update_one(
        {"_id": NAME}, {"$setOnInsert": {"applied_at": datetime.now(UTC)}}, upsert=True
    )
    return count


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument(
        "--apply", action="store_true", help="remove it (default: only count)"
    )
    args = parser.parse_args(argv)
    with MongoClient(settings.mongo_uri) as client:
        count = remove_payloads(client[settings.mongo_db_name], args.apply)
    if args.apply:
        print(f"  removed the content of {count} e-mail record(s)\nDone.")
    else:
        print(f"  {count} e-mail record(s) still hold their content")
        print("Nothing changed. Run again with --apply to remove it.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
