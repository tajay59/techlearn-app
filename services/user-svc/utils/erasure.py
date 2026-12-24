# pyright: strict
"""Deleting an account (DATA_SCHEMA 13.3, decision D-2): what is personal goes,
and what the person wrote stays, with a byline.

`users` keeps a minimal record: the ID, the name and two dates. Several stores
are involved and there is no transaction, so a deletion goes in steps, each
safe to repeat:

1. `begin` closes the account and notes in it, as `deletion`, who asked. From
   here on nobody can sign in to it, and a second request finds it.
2. `finish` records it in the audit log, tells the other services with
   `user.deleted`, which carries the address because notif-svc knows people by
   it, and removes the sign-ins. Only then does it replace the account, address
   and all, with the minimal record.

An interrupted deletion is finished by the next request to delete the person,
who is listed until then, or by `finish_interrupted` at the next start.

The previous release requires a user name, an address and a role of every
account, and its indexes make the first two unique. So the minimal record has
made-up ones, which say nothing about the person. They can go one release
later, with partial indexes (C-4).
"""

from datetime import UTC, datetime

import structlog
from bson import ObjectId

from techlearn_common.audit import record
from techlearn_common.mongo import Database, Document
from techlearn_common.sessions import Publish, delete_sessions

log = structlog.get_logger()

# Everyone but those of whom only the minimal record is left.
LISTED: Document = {"$or": [{"deleted_at": None}, {"deletion": {"$ne": None}}]}


async def begin(
    db: Database, user_id: ObjectId, actor: tuple[str, str]
) -> Document | None:
    """Close the account for good. None when there is no such account, or when
    it has been deleted already; a deletion that never finished is returned."""
    now = datetime.now(UTC)
    account = await db.users.find_one_and_update(
        {"_id": user_id, "deleted_at": None},
        {
            "$set": {
                "is_active": False,
                "deleted_at": now,
                "deletion": {
                    "by": actor[0],
                    "by_role": actor[1],
                    "audit_id": ObjectId(),
                },
            },
            # A link that would activate the account again.
            "$unset": {"invite_token_hash": "", "invite_expires_at": ""},
        },
        return_document=True,
    )
    return account or await db.users.find_one(
        {"_id": user_id, "deletion": {"$ne": None}}
    )


async def finish(db: Database, publish: Publish, account: Document) -> None:
    """The rest of the deletion that `begin` started."""
    user_id, deletion = str(account["_id"]), account["deletion"]
    await record(
        db,
        (deletion["by"], deletion["by_role"]),
        "user.delete",
        user_id,
        entry_id=deletion["audit_id"],
    )
    await publish("user.deleted", {"user_id": user_id, "email": account.get("email")})
    await delete_sessions(db, publish, user_id, "account_deleted")
    minimal: Document = {
        "username": f"deleted-{user_id}",
        "email": f"deleted-{user_id}@deleted.invalid",
        "full_name": account.get("full_name") or account.get("username") or "",
        "role": "viewer",
        "is_active": False,
        "created_at": account.get("created_at"),
        "deleted_at": account["deleted_at"],
    }
    await db.users.replace_one(
        {"_id": account["_id"], "deletion": {"$ne": None}}, minimal
    )


async def finish_interrupted(db: Database, publish: Publish) -> None:
    """At start-up: a deletion that the last run of the service didn't finish.
    Another worker may do the same at once, which changes nothing."""
    unfinished = await db.users.find({"deletion": {"$ne": None}}).to_list()
    for account in unfinished:
        user_id = str(account["_id"])
        try:
            await finish(db, publish, account)
            log.info("deletion_finished", user_id=user_id)
        except Exception:
            log.exception("deletion_not_finished", user_id=user_id)
