# pyright: strict
"""Review and publishing workflow (TAD section 10.3, ADR-0009).

    draft -> in_review -> approved -> published
    request-changes (from review or approved), withdraw (the author, from review)
    and unpublish go back to draft; archive works from any status,
    and unarchive brings an archived tutorial back as a draft.

What readers get is exactly what was reviewed (ADR-0009, TAD RISK-5):
- submit pins the latest saved version as workflow.review_version_id;
- approve copies it to workflow.approved_version_id;
- publish points published_version_id at the approved version, never the latest;
- push-live (editors and admins, on a published tutorial) must name the version
  it publishes: the one the editor previewed.
Saving stays allowed in every status and never moves these pointers.

Each of these versions is pinned first, so that it is kept for ever
(utils/retention.py).

Only the author submits, whether they are an author, an editor or an admin. When
the author's account has been deleted, an admin does (utils/access.py,
author_gone).

Someone else approves: neither the author nor whoever submitted it. The one
exception is an admin when there is no other active admin, or a site with a
single admin could never publish what they write. It is recorded, in
`workflow.approved_own` and in the log.

Each transition updates the tutorial only if it is still in the status it was
read in, so two transitions at the same moment can't both succeed (409). Each
one that succeeds is recorded in the audit log (Data Schema 5.18).
"""

from datetime import UTC, datetime

import structlog
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from pymongo import ReturnDocument
from redis.asyncio import Redis

from db.mongodb import get_db
from db.redis import get_cache
from kafka.producer import publish as kafka_publish
from techlearn_common.audit import Action, Version, record
from techlearn_common.mongo import Database, Document, reference
from techlearn_common.problems import Problem
from utils.access import author_gone, oid
from utils.auth import get_current_user
from utils.published_cache import invalidate_published_cache
from utils.retention import pin

log = structlog.get_logger()
router = APIRouter()

# Each action: the statuses it is for (none named: any), and where it leads
VALID_TRANSITIONS: dict[str, tuple[tuple[str, ...], str]] = {
    "submit": (("draft",), "in_review"),
    "withdraw": (("in_review",), "draft"),
    "request-changes": (("in_review", "approved"), "draft"),
    "approve": (("in_review",), "approved"),
    "publish": (("approved",), "published"),
    "unpublish": (("published",), "draft"),
    "archive": ((), "archived"),
    "unarchive": (("archived",), "draft"),
}

ROLE_PERMISSIONS = {
    "submit": ["author", "editor", "admin"],  # see _check_may_submit
    "withdraw": ["author", "editor", "admin"],  # only what they wrote themselves
    "request-changes": ["editor", "admin"],
    "approve": ["editor", "admin"],
    "publish": ["admin"],
    "unpublish": ["admin"],
    "archive": ["admin"],
    "unarchive": ["admin"],
}

PUSH_LIVE_ROLES = ("editor", "admin")

# What isn't a transition, and the status it needs. Only what is archived can
# be deleted (decision D-5): deleting takes the versions with it.
_NEEDED = {"push-live": ("published",), "delete": ("archived",)}

_RECORDED_AS: dict[str, Action] = {
    "submit": "tutorial.submit",
    "withdraw": "tutorial.withdraw",
    "request-changes": "tutorial.request_changes",
    "approve": "tutorial.approve",
    "publish": "tutorial.publish",
    "unpublish": "tutorial.unpublish",
    "archive": "tutorial.archive",
    "unarchive": "tutorial.unarchive",
}

_PINNED = [
    "workflow.review_version_id",
    "workflow.review_version_number",
    "workflow.approved_version_id",
    "workflow.approved_version_number",
]


class PushLiveIn(BaseModel):
    version_id: str


def version_details(version_id: object, number: int | None) -> Version:
    """The version an action was about, for its audit entry."""
    details: Version = {}
    if version_id:
        details["version_id"] = str(version_id)
    if number is not None:
        details["version_number"] = number
    return details


def _now() -> datetime:
    return datetime.now(UTC)


async def _load(db: Database, tutorial_id: str) -> Document:
    tutorial = await db.tutorials.find_one({"_id": oid(tutorial_id)})
    if not tutorial:
        raise HTTPException(status_code=404)
    return tutorial


def _allowed_actions(status: str, role: str, own: bool) -> list[str]:
    allowed = [
        action
        for action, (from_statuses, to_status) in VALID_TRANSITIONS.items()
        if (not from_statuses or status in from_statuses)
        and to_status != status
        and role in ROLE_PERMISSIONS[action]
        # An editor submits only their own (_check_may_submit)
        and (action != "submit" or own or role == "admin")
        and (action != "withdraw" or own)
    ]
    if status == "published" and role in PUSH_LIVE_ROLES:
        allowed.append("push-live")
    if status == "archived" and role == "admin":
        allowed.append("delete")
    return allowed


def refused_transition(
    what: str, action: str, item: Document, user_id: str, role: str
) -> Problem:
    """The answer to an action in the wrong state, for tutorials and series:
    what the state is, and what the caller may do in it (decision A-8)."""
    needed = _NEEDED.get(action) or VALID_TRANSITIONS[action][0]
    status: str = item["status"]
    own = str(item.get("author_id")) == user_id
    return Problem(
        "invalid-transition",
        f"{what} must be {' or '.join(map(repr, needed))} to perform '{action}'",
        current_status=status,
        allowed_actions=_allowed_actions(status, role, own),
    )


def version_gone(what: str) -> Problem:
    """The nightly run deleted the version a moment ago (utils/retention.py)."""
    return Problem(
        "edited-meanwhile", f"The {what} changed meanwhile; reload and try again"
    )


def _check(action: str, tutorial: Document, user_id: str, role: str) -> None:
    if role not in ROLE_PERMISSIONS[action]:
        raise HTTPException(status_code=403)
    from_statuses, _ = VALID_TRANSITIONS[action]
    if from_statuses and tutorial["status"] not in from_statuses:
        raise refused_transition("Tutorial", action, tutorial, user_id, role)


async def _check_may_submit(
    db: Database, tutorial: Document, user_id: str, role: str
) -> None:
    own = str(tutorial.get("author_id")) == user_id
    if own and role in ROLE_PERMISSIONS["submit"]:
        return
    if role == "admin" and await author_gone(db, tutorial):
        return
    raise HTTPException(
        status_code=403, detail="Only the tutorial's author can submit it"
    )


async def approves_own(
    db: Database, what: str, item: Document, user_id: str, role: str
) -> bool:
    """Whether this approval, of a tutorial or a series, is of the caller's own
    work. Refused, unless the caller is the only active admin."""
    wf: Document = item.get("workflow") or {}
    if user_id not in (str(item.get("author_id")), str(wf.get("submitted_by"))):
        return False
    others: Document = {"role": "admin", "is_active": True}
    if ObjectId.is_valid(user_id):
        others["_id"] = {"$ne": ObjectId(user_id)}
    if role != "admin" or await db.users.find_one(others, {"_id": 1}):
        raise HTTPException(
            status_code=403,
            detail=f"Someone else has to approve a {what} you wrote or submitted",
        )
    return True


async def _apply(
    db: Database,
    tutorial: Document,
    action: str,
    current_user: tuple[str, str],
    version: Version,
    set_fields: Document | None = None,
    unset_fields: list[str] | None = None,
) -> Document:
    """Move the tutorial to the action's status, only if nobody moved it first,
    and record who did it, to which version."""
    _, to_status = VALID_TRANSITIONS[action]
    update: Document = {
        "$set": {"status": to_status, "updated_at": _now(), **(set_fields or {})}
    }
    if unset_fields:
        update["$unset"] = {f: "" for f in unset_fields}
    result = await db.tutorials.find_one_and_update(
        {"_id": tutorial["_id"], "status": tutorial["status"]},
        update,
        return_document=ReturnDocument.AFTER,
    )
    if result is None:
        raise Problem(
            "edited-meanwhile", "The tutorial changed meanwhile; reload and try again"
        )
    await record(
        db,
        current_user,
        _RECORDED_AS[action],
        tutorial["_id"],
        name=tutorial.get("title") or "",
        from_status=tutorial["status"],
        to_status=to_status,
        **version,
    )
    return result


def _workflow_out(tutorial: Document) -> Document:
    wf: Document = tutorial.get("workflow") or {}
    return {
        "status": tutorial["status"],
        "review_version_id": str(wf["review_version_id"])
        if wf.get("review_version_id")
        else None,
        "approved_version_id": str(wf["approved_version_id"])
        if wf.get("approved_version_id")
        else None,
        "published_version_id": str(tutorial["published_version_id"])
        if tutorial.get("published_version_id")
        else None,
    }


@router.post("/{tutorial_id}/submit")
async def submit(
    tutorial_id: str,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_id, role = current_user
    tutorial = await _load(db, tutorial_id)
    await _check_may_submit(db, tutorial, user_id, role)
    _check("submit", tutorial, user_id, role)
    latest = await db.versions.find_one(
        {"tutorial_id": tutorial["_id"]},
        {"_id": 1, "version_number": 1},
        sort=[("version_number", -1)],
    )
    if not latest:
        raise Problem("conflict", "Save the tutorial before submitting it for review")
    if not await pin(db, "versions", latest["_id"], "review"):
        raise version_gone("tutorial")
    result = await _apply(
        db,
        tutorial,
        "submit",
        current_user,
        version_details(latest["_id"], latest["version_number"]),
        {
            "workflow.submitted_at": _now(),
            "workflow.submitted_by": reference(user_id),
            "workflow.review_version_id": latest["_id"],
            "workflow.review_version_number": latest["version_number"],
        },
        [
            "workflow.approved_version_id",
            "workflow.approved_version_number",
            "workflow.approved_own",
        ],
    )
    await kafka_publish(
        "tutorial.submitted",
        {
            "tutorial_id": tutorial_id,
            "author_id": user_id,
            "version_id": str(latest["_id"]),
        },
    )
    return _workflow_out(result)


@router.post("/{tutorial_id}/withdraw")
async def withdraw(
    tutorial_id: str,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    """The author takes back what they submitted, before anyone approves it."""
    user_id, role = current_user
    tutorial = await _load(db, tutorial_id)
    if str(tutorial.get("author_id")) != user_id:
        raise HTTPException(
            status_code=403, detail="Only the tutorial's author can take it back"
        )
    _check("withdraw", tutorial, user_id, role)
    wf: Document = tutorial.get("workflow") or {}
    result = await _apply(
        db,
        tutorial,
        "withdraw",
        current_user,
        version_details(wf.get("review_version_id"), wf.get("review_version_number")),
        {"workflow.withdrawn_at": _now()},
        _PINNED,
    )
    return _workflow_out(result)


@router.post("/{tutorial_id}/request-changes")
async def request_changes(
    tutorial_id: str,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_id, role = current_user
    tutorial = await _load(db, tutorial_id)
    _check("request-changes", tutorial, user_id, role)
    wf: Document = tutorial.get("workflow") or {}
    result = await _apply(
        db,
        tutorial,
        "request-changes",
        current_user,
        version_details(wf.get("review_version_id"), wf.get("review_version_number")),
        {
            "workflow.changes_requested_at": _now(),
            "workflow.changes_requested_by": reference(user_id),
        },
        _PINNED,
    )
    return _workflow_out(result)


@router.post("/{tutorial_id}/approve")
async def approve(
    tutorial_id: str,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_id, role = current_user
    tutorial = await _load(db, tutorial_id)
    _check("approve", tutorial, user_id, role)
    wf: Document = tutorial.get("workflow") or {}
    if not wf.get("review_version_id") or not await pin(
        db, "versions", wf["review_version_id"], "approved"
    ):
        raise Problem(
            "invalid-transition",
            "No version is pinned for review; request changes and submit again",
        )
    own = await approves_own(db, "tutorial", tutorial, user_id, role)
    result = await _apply(
        db,
        tutorial,
        "approve",
        current_user,
        version_details(wf["review_version_id"], wf.get("review_version_number")),
        {
            "workflow.approved_own": own,
            "workflow.approved_by": reference(user_id),
            "workflow.approved_at": _now(),
            "workflow.approved_version_id": wf["review_version_id"],
            "workflow.approved_version_number": wf.get("review_version_number"),
        },
    )
    if own:
        log.warning("own_tutorial_approved", tutorial_id=tutorial_id, admin_id=user_id)
    await kafka_publish(
        "tutorial.approved",
        {
            "tutorial_id": tutorial_id,
            "approved_by": user_id,
            "version_id": str(wf["review_version_id"]),
        },
    )
    return _workflow_out(result)


@router.post("/{tutorial_id}/publish")
async def publish_tutorial(
    tutorial_id: str,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
    cache: Redis = Depends(get_cache),
):
    user_id, role = current_user
    tutorial = await _load(db, tutorial_id)
    _check("publish", tutorial, user_id, role)
    wf: Document = tutorial.get("workflow") or {}
    approved_id = wf.get("approved_version_id")
    if (
        not approved_id
        or not await db.versions.find_one(
            {"_id": approved_id, "tutorial_id": tutorial["_id"]}, {"_id": 1}
        )
        or not await pin(db, "versions", approved_id, "published")
    ):
        raise Problem(
            "invalid-transition",
            "No approved version to publish; request changes and submit again",
        )
    result = await _apply(
        db,
        tutorial,
        "publish",
        current_user,
        version_details(approved_id, wf.get("approved_version_number")),
        {
            "published_version_id": approved_id,
            "published_at": _now(),
            "workflow.published_by": reference(user_id),
        },
    )
    await invalidate_published_cache(cache)
    await kafka_publish(
        "tutorial.published", {"tutorial_id": tutorial_id, "slug": tutorial["slug"]}
    )
    return _workflow_out(result)


@router.post("/{tutorial_id}/unpublish")
async def unpublish(
    tutorial_id: str,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
    cache: Redis = Depends(get_cache),
):
    user_id, role = current_user
    tutorial = await _load(db, tutorial_id)
    _check("unpublish", tutorial, user_id, role)
    published = await db.versions.find_one(
        {"_id": tutorial.get("published_version_id")}, {"version_number": 1}
    )
    result = await _apply(
        db,
        tutorial,
        "unpublish",
        current_user,
        version_details(published["_id"], published["version_number"])
        if published
        else {},
        None,
        _PINNED,
    )
    await invalidate_published_cache(cache)
    await kafka_publish("tutorial.unpublished", {"tutorial_id": tutorial_id})
    return _workflow_out(result)


@router.post("/{tutorial_id}/push-live")
async def push_live(
    tutorial_id: str,
    body: PushLiveIn,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
    cache: Redis = Depends(get_cache),
):
    """Publish a newer version of a published tutorial without a new review
    (PRD PUB-5). The request names the version the editor previewed."""
    user_id, role = current_user
    if role not in PUSH_LIVE_ROLES:
        raise HTTPException(status_code=403)
    tutorial = await _load(db, tutorial_id)
    if tutorial["status"] != "published":
        raise refused_transition("Tutorial", "push-live", tutorial, user_id, role)
    version = await db.versions.find_one(
        {"_id": oid(body.version_id), "tutorial_id": tutorial["_id"]},
        {"_id": 1, "version_number": 1},
    )
    if not version:
        raise HTTPException(
            status_code=422, detail="That version doesn't belong to this tutorial"
        )
    if not await pin(db, "versions", version["_id"], "published"):
        raise version_gone("tutorial")
    result = await db.tutorials.find_one_and_update(
        {"_id": tutorial["_id"], "status": "published"},
        {
            "$set": {
                "published_version_id": version["_id"],
                "updated_at": _now(),
                "workflow.pushed_live_by": reference(user_id),
                "workflow.pushed_live_at": _now(),
            }
        },
        return_document=ReturnDocument.AFTER,
    )
    if result is None:
        raise Problem(
            "edited-meanwhile", "The tutorial changed meanwhile; reload and try again"
        )
    await record(
        db,
        current_user,
        "tutorial.push_live",
        tutorial["_id"],
        name=tutorial.get("title") or "",
        from_status="published",
        to_status="published",
        **version_details(version["_id"], version["version_number"]),
    )
    await invalidate_published_cache(cache)
    await kafka_publish(
        "tutorial.published", {"tutorial_id": tutorial_id, "slug": tutorial["slug"]}
    )
    return _workflow_out(result)


@router.post("/{tutorial_id}/archive")
async def archive(
    tutorial_id: str,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
    cache: Redis = Depends(get_cache),
):
    user_id, role = current_user
    tutorial = await _load(db, tutorial_id)
    _check("archive", tutorial, user_id, role)
    result = await _apply(
        db,
        tutorial,
        "archive",
        current_user,
        {},
        {"workflow.archived_by": reference(user_id), "workflow.archived_at": _now()},
    )
    if tutorial["status"] == "published":
        await invalidate_published_cache(cache)
    return _workflow_out(result)


@router.post("/{tutorial_id}/unarchive")
async def unarchive(
    tutorial_id: str,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    """Back to draft, whatever it was before: it reaches readers again only
    through review."""
    user_id, role = current_user
    tutorial = await _load(db, tutorial_id)
    _check("unarchive", tutorial, user_id, role)
    result = await _apply(
        db,
        tutorial,
        "unarchive",
        current_user,
        {},
        {
            "workflow.unarchived_by": reference(user_id),
            "workflow.unarchived_at": _now(),
        },
        _PINNED,
    )
    return _workflow_out(result)
