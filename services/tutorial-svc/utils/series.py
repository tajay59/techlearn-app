"""Rules for series (PRD SER-1 to SER-10, Data Schema 5.20).

A series follows the tutorial workflow (`routers/publishing.py`): the same
statuses, transitions and roles, and readers get only the published snapshot.
Two differences, both because a series page is a small form, not a page tree:
- there is no editing lock; a save names the version it started from and is
  refused if another save came first (decision C-10);
- the series' own author submits it whatever their role.
As with a tutorial, an admin submits it once the author's account is deleted,
and someone else approves it (`approves_own`).

Membership is `tutorials.series_id`, set by a conditional update so that a
tutorial is in one series at most (SER-7). A series keeps its claim on a
tutorial while its latest version or any pinned version (under review,
approved, published) lists it: otherwise another series could claim a
tutorial that readers still see in this one.

The functions here don't touch the database, so they are tested on their own.
"""

from fastapi import HTTPException

from routers.publishing import (
    ROLE_PERMISSIONS,
    VALID_TRANSITIONS,
    refused_transition,
)
from techlearn_common.problems import Problem
from utils.access import EDITOR_ROLES, can_edit

# Statuses of a tutorial a reader can open from a series page. Archived or
# deleted tutorials are left out of the page; the others are "coming soon".
READABLE = "published"
HIDDEN = {"archived"}


def check_may_edit(series: dict, user_id: str, role: str) -> None:
    if not can_edit(series, user_id, role):
        raise HTTPException(status_code=403, detail="You can't edit this series")


def check_transition(
    action: str, series: dict, user_id: str, role: str, author_gone: bool = False
) -> None:
    """The tutorial rules (ROLE_PERMISSIONS), except that the series' author
    submits it and takes it back whatever their role."""
    if action == "submit":
        own = str(series.get("author_id")) == user_id
        if not own and not (role == "admin" and author_gone):
            raise HTTPException(
                status_code=403, detail="Only the series' author can submit it"
            )
    elif action == "withdraw":
        if str(series.get("author_id")) != user_id:
            raise HTTPException(
                status_code=403, detail="Only the series' author can take it back"
            )
    elif role not in ROLE_PERMISSIONS[action]:
        raise HTTPException(status_code=403)
    from_statuses, _ = VALID_TRANSITIONS[action]
    if from_statuses and series["status"] not in from_statuses:
        raise refused_transition("Series", action, series, user_id, role)


def check_ready_for_review(content: dict) -> None:
    """What a series page needs before an editor reads it. The cover, what
    readers will build, the difficulty and the track may follow later."""
    missing = []
    if not (content.get("title") or "").strip():
        missing.append("a title")
    if not (content.get("summary") or "").strip():
        missing.append("a summary")
    if not content.get("items"):
        missing.append("at least one tutorial")
    if missing:
        raise Problem(
            "conflict", "Add " + " and ".join(missing) + " before submitting the series"
        )


def item_ids(content: dict | None) -> list[str]:
    return [str(i["tutorial_id"]) for i in (content or {}).get("items") or []]


def check_items(
    new_ids: list[str],
    previous_ids: list[str],
    tutorials: dict[str, dict],
    series_id: str,
    user_id: str,
    role: str,
    previous_titles: dict[str, str] | None = None,
) -> None:
    """The tutorials a save names: each once, each existing, none in another
    series, and an author adds only their own (SER-7, SER-10). A tutorial that
    the previous version already listed may stay, whoever added it.
    `previous_titles` names one that was deleted since."""
    if len(set(new_ids)) != len(new_ids):
        raise HTTPException(
            status_code=422, detail="A tutorial can be in the series only once"
        )
    for tid in new_ids:
        tutorial = tutorials.get(tid)
        if tutorial is None:
            title = (previous_titles or {}).get(tid)
            raise HTTPException(
                status_code=422,
                detail=f"“{title}” has been deleted. Take it out of the list, then save"
                if title
                else "A tutorial in the list doesn't exist any more. Take it out, then save",
            )
        other = tutorial.get("series_id")
        if other and str(other) != series_id:
            raise Problem(
                "conflict",
                f"“{tutorial.get('title', tid)}” is already in another series",
            )
        if tid in previous_ids or role in EDITOR_ROLES:
            continue
        if str(tutorial.get("author_id")) != user_id:
            raise HTTPException(
                status_code=403,
                detail=f"Only an editor or admin can add “{tutorial.get('title', tid)}”, another author's tutorial",
            )


def pinned_version_ids(series: dict) -> list:
    """The version that may still reach readers in the series' status: the
    one under review, the approved one, or the published one. Pins from
    earlier rounds stay in `workflow` as a record, but no longer count."""
    wf = series.get("workflow") or {}
    pin = {
        "in_review": wf.get("review_version_id"),
        "approved": wf.get("approved_version_id"),
        "published": series.get("published_version_id"),
    }.get(series.get("status") or "")
    return [pin] if pin else []


def public_parts(content: dict, tutorials: dict[str, dict]) -> list[dict]:
    """The parts readers see, in the snapshot's order (SER-1, SER-5).

    A published tutorial links to itself and shows its title as published.
    Any other one is "coming soon" under the title copied into the snapshot,
    the text an editor approved, never an unreviewed draft title. A tutorial
    that was deleted or archived is left out, and the parts are numbered
    without it."""
    parts = []
    for item in content.get("items") or []:
        tid = str(item["tutorial_id"])
        tutorial = tutorials.get(tid)
        if tutorial is None or tutorial.get("status") in HIDDEN:
            continue
        available = tutorial.get("status") == READABLE
        metadata = tutorial.get("metadata") or {}
        parts.append(
            {
                "number": len(parts) + 1,
                "tutorial_id": tid,
                "title": tutorial.get("title")
                if available
                else item.get("title") or "",
                "slug": tutorial.get("slug") if available else None,
                "available": available,
                "read_time_minutes": metadata.get("read_time_minutes"),
                "difficulty": metadata.get("difficulty"),
            }
        )
    return parts


def total_minutes(parts: list[dict]) -> int | None:
    """Added up when the page is shown, not stored (Data Schema 5.20)."""
    times = [
        p["read_time_minutes"]
        for p in parts
        if isinstance(p.get("read_time_minutes"), int)
    ]
    return sum(times) if times else None


def listing(content: dict, track: dict | None) -> dict:
    """The copy of the published snapshot that lists and search read (SER-4)."""
    return {
        "title": content.get("title") or "",
        "summary": content.get("summary") or "",
        "cover_asset_id": content.get("cover_asset_id"),
        "difficulty": content.get("difficulty"),
        "track_id": track["_id"] if track else None,
        "category": track["name"] if track else None,
        "tutorial_ids": [i["tutorial_id"] for i in content.get("items") or []],
        "tutorial_count": len(content.get("items") or []),
    }
