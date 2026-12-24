"""Ending a person's sign-in sessions (ADR-0030).

auth-svc owns the `sessions` collection: it creates a record at each sign-in
and changes it at each refresh. Two services end sessions: auth-svc (sign-out,
"Sign out everywhere", a password reset) and user-svc (a role change, a
deactivation, a deletion). Both do it here, so an ended session looks the same
whoever ended it, and its WebSockets are always closed.
"""

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # this module needs none of the extras
    from techlearn_common.mongo import Database, Document

SESSION_ENDED = "session.ended"

Publish = Callable[[str, dict[str, Any]], Awaitable[None]]


async def end_sessions(
    db: Database,
    publish: Publish,
    user_id: str,
    reason: str,
    session_id: str | None = None,
) -> int:
    """End one session of a person, or all of them, and return how many ended.

    The refresh token of an ended session stops working at once. Its access
    token runs out within 15 minutes. The event makes tutorial-svc close the
    WebSockets that the session opened.
    """
    query: Document = {"user_id": user_id, "ended_at": None}
    if session_id is not None:
        query["_id"] = session_id
    result = await db.sessions.update_many(
        query, {"$set": {"ended_at": datetime.now(UTC), "end_reason": reason}}
    )
    await publish(
        SESSION_ENDED, {"user_id": user_id, "session_id": session_id, "reason": reason}
    )
    return result.modified_count


async def delete_sessions(
    db: Database, publish: Publish, user_id: str, reason: str
) -> None:
    """End all of a person's sessions and forget them: they say when the person
    signed in, and on which devices (DATA_SCHEMA 13.3)."""
    await end_sessions(db, publish, user_id, reason)
    await db.sessions.delete_many({"user_id": user_id})
