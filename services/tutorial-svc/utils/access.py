# pyright: strict
"""Who may work on a tutorial (TAD section 9.3).

Editing (taking the lock, reading the draft page tree, saving, restoring a
version, seeing versions) is for the tutorial's author, if they have the
`author` role, and for any editor or admin. Before this check, any signed-in
user could do it (TAD RISK-3, RISK-4).
"""

from bson import ObjectId
from fastapi import HTTPException

from techlearn_common.mongo import Database, Document
from techlearn_common.mongo import object_id as oid
from techlearn_common.problems import Problem

EDITOR_ROLES = {"editor", "admin"}


def own_id(user_id: str) -> Document:
    """Matches `author_id`, which create_tutorial stores as a string; older ones
    may hold an ObjectId."""
    ids: list[str | ObjectId] = [user_id]
    if ObjectId.is_valid(user_id):
        ids.append(ObjectId(user_id))
    return {"$in": ids}


def tutorial_locked(holder: str, holder_id: str | None, since: str | None) -> Problem:
    """Someone else is editing: who, and since when."""
    return Problem(
        "tutorial-locked",
        f"{holder} is editing this tutorial.",
        locked_by=holder,
        locked_by_id=holder_id,
        since=since,
    )


def can_edit(tutorial: Document, user_id: str, role: str) -> bool:
    if role in EDITOR_ROLES:
        return True
    return role == "author" and str(tutorial.get("author_id")) == user_id


async def author_gone(db: Database, item: Document) -> bool:
    """Whether the account of a tutorial's or series' author was deleted. The
    work stays, and an admin then submits it in the author's place, or it could
    never leave draft again (DATA_SCHEMA 13.3). A record with the person's name
    is kept, and says when they went."""
    author_id = str(item.get("author_id"))
    if not ObjectId.is_valid(author_id):
        return True
    return not await db.users.find_one(
        {"_id": ObjectId(author_id), "deleted_at": None}, {"_id": 1}
    )


async def get_editable_tutorial(
    db: Database, tutorial_id: str, user_id: str, role: str
) -> Document:
    tutorial = await db.tutorials.find_one({"_id": oid(tutorial_id)})
    if not tutorial:
        raise HTTPException(status_code=404)
    if not can_edit(tutorial, user_id, role):
        raise HTTPException(status_code=403, detail="You can't edit this tutorial")
    return tutorial
