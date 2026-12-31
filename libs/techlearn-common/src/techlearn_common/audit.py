# pyright: strict
"""The audit log: who did what, and when (Data Schema 5.18, PRD PUB-7).

    await record(db, current_user, "tutorial.approve", tutorial_id,
                 from_status="in_review", to_status="approved")

The service that performs an action calls this right after its own write has
succeeded, and entries are only ever inserted (decision C-7). `current_user` is
what the token check returns, `(user_id, role)`; None means that the system did
it, such as the nightly purge.

`record` never raises, because the action has been done and must not be answered
with an error. A failed write is tried again; if it can't be stored at all, the
whole entry goes into the log as `audit_write_failed`, at level error, from
which it can be put back by hand. So an action is never missing in silence.

An entry holds IDs, statuses, roles and the names of changed fields. `Details`
lists everything it may hold: never a value that an admin typed in, such as a
password, and nothing about a person but their ID and role. `name` is what a
tutorial, a track or another thing was called at the time, so that its entries
can still be read once it is gone. It isn't used for people or for files.
"""

import asyncio
import time
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from typing import Any, Literal, TypedDict, Unpack

import structlog
from bson import ObjectId
from pymongo.database import Database as SyncDatabase
from pymongo.errors import DuplicateKeyError

from techlearn_common.mongo import Database, Document
from techlearn_common.times import rfc3339

log = structlog.get_logger("audit")

Action = Literal[
    "tutorial.submit",
    "tutorial.withdraw",
    "tutorial.request_changes",
    "tutorial.approve",
    "tutorial.publish",
    "tutorial.push_live",
    "tutorial.unpublish",
    "tutorial.archive",
    "tutorial.unarchive",
    "tutorial.delete",
    "series.submit",
    "series.withdraw",
    "series.request_changes",
    "series.approve",
    "series.publish",
    "series.push_live",
    "series.unpublish",
    "series.archive",
    "series.unarchive",
    "series.delete",
    "user.invite",
    "user.role_change",
    "user.activate",
    "user.deactivate",
    "user.second_factor_reset",
    "user.delete",
    "settings.update",
    "theme.update",
    "banners.update",
    "track.create",
    "track.update",
    "track.delete",
    "font_pairing.create",
    "font_pairing.update",
    "font_pairing.delete",
    "product.create",
    "product.update",
    "product.delete",
    "broker.create",
    "broker.update",
    "broker.delete",
    "lock.force_release",
    "asset.purge",
]

TargetType = Literal[
    "tutorial",
    "series",
    "user",
    "settings",
    "track",
    "font_pairing",
    "product",
    "broker",
    "lock",
    "asset",
]

# Actions whose name doesn't start with the kind of thing they act on.
_OTHER_TARGETS = {"theme": "settings", "banners": "settings"}

# The settings are one document, with this ID.
PLATFORM = "platform"

SYSTEM = "system"  # the role of an entry without an actor

TRIES = 3
TRY_SECONDS = 3
RETRY_DELAY = 0.3  # seconds; twice as long before the last try


class Version(TypedDict, total=False):
    """Which version of a tutorial or series an action was about."""

    version_id: str
    version_number: int


class Details(Version, total=False):
    """Everything an entry may say about an action."""

    name: str
    from_status: str
    to_status: str
    role: str
    role_from: str
    role_to: str
    changed_fields: Sequence[str]


def changed_fields(
    before: Mapping[str, Any], after: Mapping[str, Any], prefix: str = ""
) -> list[str]:
    """The names of the fields that a change gave another value, without the
    time and author of the change itself: a page often sends every field back."""
    return [
        f"{prefix}{name}"
        for name, value in after.items()
        if name not in ("updated_at", "updated_by") and before.get(name) != value
    ]


def _entry(
    actor: tuple[str, str] | None,
    action: Action,
    target_id: object,
    entry_id: ObjectId | None,
    details: Details,
) -> Document:
    user_id, role = actor or (None, SYSTEM)
    kind = action.partition(".")[0]
    entry: Document = {
        "_id": entry_id or ObjectId(),
        "at": datetime.now(UTC),
        "actor_id": ObjectId(user_id) if ObjectId.is_valid(user_id) else user_id,
        "actor_role": role,
        "action": action,
        "target_type": _OTHER_TARGETS.get(kind, kind),
        "target_id": str(target_id),
    }
    if details:
        entry["details"] = dict(details)
        if "changed_fields" in details:
            entry["details"]["changed_fields"] = sorted(set(details["changed_fields"]))
    return entry


def _not_stored(entry: Document, error: BaseException | None) -> None:
    log.error(
        "audit_write_failed",
        audit_id=str(entry["_id"]),
        at=rfc3339(entry["at"]),
        actor_id=str(entry["actor_id"]) if entry["actor_id"] else None,
        actor_role=entry["actor_role"],
        action=entry["action"],
        target_type=entry["target_type"],
        target_id=entry["target_id"],
        details=entry.get("details"),
        error=repr(error),
    )


async def record(
    db: Database,
    actor: tuple[str, str] | None,
    action: Action,
    target_id: object,
    *,
    entry_id: ObjectId | None = None,
    **details: Unpack[Details],
) -> None:
    """Add an entry. Give `entry_id` when the same action may be recorded again,
    by work that is resumed after an interruption: it is then stored once."""
    entry = _entry(actor, action, target_id, entry_id, details)
    error: BaseException | None = None
    for attempt in range(TRIES):
        try:
            if attempt:
                await asyncio.sleep(RETRY_DELAY * attempt)
            async with asyncio.timeout(TRY_SECONDS):
                await db.audit_log.insert_one(entry)
            return
        except DuplicateKeyError:
            return  # stored by an earlier try whose answer was lost
        except asyncio.CancelledError as exc:
            _not_stored(entry, exc)
            raise
        except Exception as exc:
            error = exc
    _not_stored(entry, error)


def record_sync(
    db: SyncDatabase[Document],
    actor: tuple[str, str] | None,
    action: Action,
    target_id: object,
    **details: Unpack[Details],
) -> None:
    """`record`, for Celery tasks (the synchronous PyMongo client)."""
    entry = _entry(actor, action, target_id, None, details)
    error: Exception | None = None
    for attempt in range(TRIES):
        try:
            if attempt:
                time.sleep(RETRY_DELAY * attempt)
            db.audit_log.insert_one(entry)
            return
        except DuplicateKeyError:
            return
        except Exception as exc:
            error = exc
    _not_stored(entry, error)
