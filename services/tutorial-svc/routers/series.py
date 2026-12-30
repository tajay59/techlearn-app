"""Series: one project in several tutorials (PRD section 6.5, Data Schema 5.20).

Public routes give readers the published snapshot only. The others are for
the series' author, editors and admins; the workflow follows the tutorial
rules (`utils/series.py` says where it differs and why). Each tutorial in a
series is still reviewed and published on its own (SER-9): nothing here
changes a tutorial's status.
"""

import re
from datetime import UTC, datetime

import structlog
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError
from slugify import slugify

from db.mongodb import get_db
from models.series import (
    AddableTutorialOut,
    PublicSeries,
    PushLiveIn,
    SeriesCard,
    SeriesCreate,
    SeriesEditorOut,
    SeriesSave,
    SeriesSavedOut,
    SeriesSummaryOut,
    SeriesVersionOut,
    SeriesWorkflowOut,
)
from routers.publishing import (
    VALID_TRANSITIONS,
    approves_own,
    refused_transition,
    version_details,
    version_gone,
)
from techlearn_common.audit import Action, Version, record
from techlearn_common.mongo import either_form, reference
from techlearn_common.paging import Page, Paging
from techlearn_common.problems import Problem
from utils import series as rules
from utils.access import EDITOR_ROLES, author_gone, oid
from utils.auth import get_current_user
from utils.retention import new_pins, pin
from utils.slug import MAX_SLUG_LENGTH

log = structlog.get_logger()
router = APIRouter()

MAX_LIST = 200


def _now() -> datetime:
    return datetime.now(UTC)


def _str(value) -> str | None:
    return str(value) if value is not None else None


# ── Loading ──────────────────────────────────────────────────────────────────


async def _load(db, series_id: str) -> dict:
    series = await db.series.find_one({"_id": oid(series_id)})
    if not series:
        raise HTTPException(status_code=404)
    return series


async def _latest(db, series_id: ObjectId) -> dict | None:
    return await db.series_versions.find_one(
        {"series_id": series_id}, sort=[("version_number", -1)]
    )


async def _version(db, series_id: ObjectId, version_id) -> dict | None:
    if not version_id:
        return None
    return await db.series_versions.find_one(
        {"_id": version_id, "series_id": series_id}
    )


async def _tutorials(db, ids: list[str], projection: dict) -> dict[str, dict]:
    oids = [ObjectId(i) for i in ids if ObjectId.is_valid(i)]
    if not oids:
        return {}
    docs = await db.tutorials.find({"_id": {"$in": oids}}, projection).to_list(
        length=len(oids)
    )
    return {str(d["_id"]): d for d in docs}


async def _track(db, track_id) -> dict | None:
    if not track_id:
        return None
    return await db.tracks.find_one(
        {"_id": ObjectId(track_id) if isinstance(track_id, str) else track_id}
    )


async def _author_names(db, ids: set[str]) -> dict[str, str]:
    oids = [ObjectId(i) for i in ids if i and ObjectId.is_valid(i)]
    if not oids:
        return {}
    users = await db.users.find(
        {"_id": {"$in": oids}}, {"full_name": 1, "username": 1}
    ).to_list(length=len(oids))
    return {str(u["_id"]): u.get("full_name") or u.get("username") or "" for u in users}


# ── Shapes ───────────────────────────────────────────────────────────────────


def _content_out(content: dict) -> dict:
    return {
        "title": content.get("title") or "",
        "summary": content.get("summary") or "",
        "what_you_build": content.get("what_you_build") or "",
        "cover_asset_id": content.get("cover_asset_id"),
        "difficulty": content.get("difficulty"),
        "track_id": _str(content.get("track_id")),
        "items": [
            {"tutorial_id": str(i["tutorial_id"]), "title": i.get("title") or ""}
            for i in content.get("items") or []
        ],
    }


def _workflow_out(series: dict) -> dict:
    wf = series.get("workflow") or {}
    return {
        "status": series["status"],
        "review_version_id": _str(wf.get("review_version_id")),
        "approved_version_id": _str(wf.get("approved_version_id")),
        "published_version_id": _str(series.get("published_version_id")),
    }


async def _public(db, series: dict, version: dict, preview: bool = False) -> dict:
    content = version["content"]
    tutorials = await _tutorials(
        db, rules.item_ids(content), {"title": 1, "slug": 1, "status": 1, "metadata": 1}
    )
    parts = rules.public_parts(content, tutorials)
    track = await _track(db, content.get("track_id"))
    return {
        "id": str(series["_id"]),
        "slug": series["slug"],
        "title": content.get("title") or "",
        "summary": content.get("summary") or "",
        "what_you_build": content.get("what_you_build") or "",
        "cover_asset_id": content.get("cover_asset_id"),
        "difficulty": content.get("difficulty"),
        "track": {
            "id": str(track["_id"]),
            "name": track["name"],
            "slug": track.get("slug", ""),
        }
        if track
        else None,
        "total_minutes": rules.total_minutes(parts),
        "parts": parts,
        "published_at": series.get("published_at"),
        "preview_version_number": version["version_number"] if preview else None,
    }


async def _editor(db, series: dict) -> dict:
    latest = await _latest(db, series["_id"])
    content = latest["content"] if latest else {"title": "", "items": []}
    tutorials = await _tutorials(
        db,
        rules.item_ids(content),
        {"title": 1, "slug": 1, "status": 1, "author_id": 1, "metadata": 1},
    )
    names = await _author_names(
        db, {str(t.get("author_id")) for t in tutorials.values()}
    )
    items = []
    for item in content.get("items") or []:
        t = tutorials.get(str(item["tutorial_id"]))
        items.append(
            {
                "tutorial_id": str(item["tutorial_id"]),
                "title": item.get("title") or "",
                "current_title": t.get("title") if t else None,
                "slug": t.get("slug") if t else None,
                "status": t.get("status") if t else None,
                "author_id": _str(t.get("author_id")) if t else None,
                "author_name": names.get(str(t.get("author_id"))) if t else None,
                "read_time_minutes": (t.get("metadata") or {}).get("read_time_minutes")
                if t
                else None,
            }
        )
    return {
        "id": str(series["_id"]),
        "slug": series["slug"],
        "author_id": str(series["author_id"]),
        "author_gone": await author_gone(db, series),
        "status": series["status"],
        "workflow": _workflow_out(series),
        "version_number": latest["version_number"] if latest else 0,
        "version_id": _str(latest["_id"]) if latest else None,
        "content": _content_out(content),
        "items": items,
        "published_at": series.get("published_at"),
        "created_at": series["created_at"],
        "updated_at": series["updated_at"],
    }


# ── Membership (SER-7) ───────────────────────────────────────────────────────


async def _claim(db, series_id: ObjectId, ids: list[str]) -> list[ObjectId]:
    """Set series_id on each tutorial that has none. Returns the ones this call
    claimed, so a failed save can give them back. A tutorial another series
    took in the meantime is a 409."""
    claimed: list[ObjectId] = []
    for tid in ids:
        t_oid = ObjectId(tid)
        result = await db.tutorials.update_one(
            {"_id": t_oid, "series_id": None}, {"$set": {"series_id": series_id}}
        )
        if result.modified_count:
            claimed.append(t_oid)
            continue
        current = await db.tutorials.find_one(
            {"_id": t_oid}, {"series_id": 1, "title": 1}
        )
        if current is None or current.get("series_id") != series_id:
            await _unclaim(db, series_id, claimed)
            title = current.get("title", tid) if current else tid
            raise Problem("conflict", f"“{title}” is already in another series")
    return claimed


async def _unclaim(db, series_id: ObjectId, ids: list[ObjectId]) -> None:
    if ids:
        await db.tutorials.update_many(
            {"_id": {"$in": ids}, "series_id": series_id}, {"$set": {"series_id": None}}
        )


async def _take_back(db, series_id: ObjectId, content: dict) -> list[str]:
    """Claim the listed tutorials that are in no series, as they are after
    archiving, and return the titles of those that another series has now."""
    ids = [i["tutorial_id"] for i in content.get("items") or []]
    await db.tutorials.update_many(
        {"_id": {"$in": ids}, "series_id": None}, {"$set": {"series_id": series_id}}
    )
    taken = await db.tutorials.find(
        {"_id": {"$in": ids}, "series_id": {"$nin": [series_id, None]}}, {"title": 1}
    ).to_list(length=len(ids) or 1)
    return [t.get("title") or "Untitled" for t in taken]


async def _release_unlisted(db, series: dict) -> None:
    """Give back the tutorials that neither the latest version nor a pinned
    one lists any more."""
    keep: set = set()
    latest = await _latest(db, series["_id"])
    versions = [latest] if latest else []
    pinned = rules.pinned_version_ids(series)
    if pinned:
        versions += await db.series_versions.find({"_id": {"$in": pinned}}).to_list(
            length=len(pinned)
        )
    for v in versions:
        keep.update(i["tutorial_id"] for i in v["content"].get("items") or [])
    await db.tutorials.update_many(
        {"series_id": series["_id"], "_id": {"$nin": list(keep)}},
        {"$set": {"series_id": None}},
    )


async def _snapshot_content(
    db, body_content, series_id: str, user_id: str, role: str, previous: dict | None
) -> dict:
    """The content to store: checked, with each tutorial's title copied in."""
    content = body_content.model_dump()
    ids = [i["tutorial_id"] for i in content["items"]]
    tutorials = await _tutorials(db, ids, {"title": 1, "author_id": 1, "series_id": 1})
    listed = (previous or {}).get("items") or []
    rules.check_items(
        ids,
        rules.item_ids(previous),
        tutorials,
        series_id,
        user_id,
        role,
        {str(i["tutorial_id"]): i.get("title") or "" for i in listed},
    )
    if content.get("track_id"):
        if not await _track(db, content["track_id"]):
            raise HTTPException(
                status_code=422, detail="Choose one of the tracks in the list"
            )
        content["track_id"] = ObjectId(content["track_id"])
    content["items"] = [
        {"tutorial_id": ObjectId(tid), "title": tutorials[tid].get("title") or ""}
        for tid in ids
    ]
    return content


async def _new_slug(db, title: str) -> str:
    base = slugify(title, max_length=MAX_SLUG_LENGTH - 6) or "series"
    slug, counter = base, 1
    while await db.series.find_one({"slug": slug}, {"_id": 1}):
        slug = f"{base}-{counter}"
        counter += 1
    return slug


# ── Public (readers) ─────────────────────────────────────────────────────────


@router.get("/published", response_model=Page[SeriesCard])
async def list_published(
    track: str | None = Query(default=None, max_length=100),
    paging: Paging = Depends(),
    db=Depends(get_db),
):
    """Published series, newest first, for the home page and tracks (SER-4).
    `track` is a track's name, as tutorials' `category` is."""
    query: dict = {"status": "published"}
    if track:
        query["listing.category"] = track
    docs, total = await paging.find(
        db.series,
        query,
        [("published_at", -1), ("_id", -1)],
        {"slug": 1, "listing": 1, "published_at": 1},
    )
    # Count the parts the series' page shows: not one deleted or archived since.
    listed = {
        i for d in docs for i in (d.get("listing") or {}).get("tutorial_ids") or []
    }
    shown = {
        t["_id"]
        for t in await db.tutorials.find(
            {"_id": {"$in": list(listed)}, "status": {"$nin": list(rules.HIDDEN)}},
            {"_id": 1},
        ).to_list(length=len(listed) or 1)
    }
    data = []
    for d in docs:
        li = d.get("listing") or {}
        data.append(
            {
                "id": str(d["_id"]),
                "slug": d["slug"],
                "title": li.get("title") or "",
                "summary": li.get("summary") or "",
                "cover_asset_id": li.get("cover_asset_id"),
                "difficulty": li.get("difficulty"),
                "category": li.get("category"),
                "tutorial_count": sum(i in shown for i in li.get("tutorial_ids") or []),
                "published_at": d.get("published_at"),
            }
        )
    return paging.answer(data, total)


@router.get("/by-slug/{slug}", response_model=PublicSeries)
async def get_by_slug(slug: str, db=Depends(get_db)):
    """The series page (SER-1): the published snapshot, with each part either
    a link or "coming soon" (SER-5)."""
    series = await db.series.find_one({"slug": slug, "status": "published"})
    if not series:
        raise HTTPException(status_code=404)
    version = await _version(db, series["_id"], series.get("published_version_id"))
    if not version:
        raise HTTPException(status_code=404)
    return await _public(db, series, version)


@router.get("/for-tutorial/{tutorial_id}", response_model=PublicSeries)
async def get_for_tutorial(tutorial_id: str, db=Depends(get_db)):
    """The published series a published tutorial is part of, for the series
    bar on the tutorial's page (SER-2). 404 when there is none."""
    t_oid = oid(tutorial_id)
    tutorial = await db.tutorials.find_one(
        {"_id": t_oid, "status": "published"}, {"series_id": 1}
    )
    if not tutorial:
        raise HTTPException(status_code=404)
    candidates = await db.series.find(
        {"listing.tutorial_ids": t_oid, "status": "published"},
    ).to_list(length=5)
    if not candidates:
        raise HTTPException(status_code=404)
    # Only one series can claim a tutorial; during a move between two
    # published series both snapshots may list it until the first is updated.
    candidates.sort(key=lambda s: s["_id"] != tutorial.get("series_id"))
    series = candidates[0]
    version = await _version(db, series["_id"], series.get("published_version_id"))
    if not version:
        raise HTTPException(status_code=404)
    return await _public(db, series, version)


# ── Authors, editors and admins ──────────────────────────────────────────────


@router.get("/addable-tutorials", response_model=list[AddableTutorialOut])
async def addable_tutorials(
    q: str = Query(default="", max_length=100),
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    """Tutorials the caller may add to a series: an author's own, or any for
    editors and admins (SER-6, SER-10). Those in a series are included, with
    their `series_id`, so the editor can say why they can't be added."""
    user_id, role = current_user
    if role not in ("author", *EDITOR_ROLES):
        raise HTTPException(status_code=403)
    query: dict = {"status": {"$ne": "archived"}}
    if role not in EDITOR_ROLES:
        query["author_id"] = either_form(user_id)
    if q.strip():
        query["title"] = {"$regex": re.escape(q.strip()), "$options": "i"}
    docs = await (
        db.tutorials.find(
            query, {"title": 1, "slug": 1, "status": 1, "author_id": 1, "series_id": 1}
        )
        .sort("updated_at", -1)
        .limit(MAX_LIST)
        .to_list(length=MAX_LIST)
    )
    names = await _author_names(db, {str(d.get("author_id")) for d in docs})
    return [
        {
            "id": str(d["_id"]),
            "title": d.get("title") or "",
            "slug": d.get("slug") or "",
            "status": d.get("status") or "draft",
            "author_id": str(d.get("author_id")),
            "author_name": names.get(str(d.get("author_id"))),
            "series_id": _str(d.get("series_id")),
        }
        for d in docs
    ]


@router.get("", response_model=Page[SeriesSummaryOut])
async def list_series(
    status_filter: str | None = Query(default=None, alias="status"),
    paging: Paging = Depends(),
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    """Authors see their own series; editors and admins see all."""
    user_id, role = current_user
    if role not in ("author", *EDITOR_ROLES):
        raise HTTPException(status_code=403)
    query: dict = {}
    if role not in EDITOR_ROLES:
        query["author_id"] = reference(user_id)
    if status_filter:
        query["status"] = status_filter
    docs, total = await paging.find(db.series, query, [("updated_at", -1), ("_id", -1)])
    out = []
    for s in docs:
        latest = await _latest(db, s["_id"])
        content = latest["content"] if latest else {}
        out.append(
            {
                "id": str(s["_id"]),
                "slug": s["slug"],
                "author_id": str(s["author_id"]),
                "status": s["status"],
                "title": content.get("title") or "",
                "tutorial_count": len(content.get("items") or []),
                "latest_version_number": latest["version_number"] if latest else 0,
                "published_at": s.get("published_at"),
                "updated_at": s["updated_at"],
            }
        )
    return paging.answer(out, total)


@router.post("", response_model=SeriesEditorOut, status_code=201)
async def create_series(
    body: SeriesCreate,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    """A new series, as a draft, with its first version (SER-6). The address
    is fixed from now on (Data Schema 5.20)."""
    user_id, role = current_user
    if role not in ("author", *EDITOR_ROLES):
        raise HTTPException(status_code=403)
    if body.slug and await db.series.find_one({"slug": body.slug}, {"_id": 1}):
        raise Problem(
            "already-exists", "Another series already has this address", field="slug"
        )
    series_id = ObjectId()
    content = await _snapshot_content(
        db, body.content, str(series_id), user_id, role, None
    )
    now = _now()
    doc = {
        "_id": series_id,
        "slug": body.slug or await _new_slug(db, body.content.title),
        "author_id": reference(user_id),
        "status": "draft",
        "published_version_id": None,
        "published_at": None,
        "workflow": {},
        "listing": None,
        "created_at": now,
        "updated_at": now,
    }
    try:
        await db.series.insert_one(doc)
    except DuplicateKeyError as exc:
        raise Problem(
            "already-exists", "Another series already has this address", field="slug"
        ) from exc
    try:
        claimed = await _claim(
            db, series_id, [str(i["tutorial_id"]) for i in content["items"]]
        )
    except HTTPException:
        await db.series.delete_one({"_id": series_id})
        raise
    try:
        await db.series_versions.insert_one(
            {
                "series_id": series_id,
                "version_number": 1,
                "created_at": now,
                "created_by": doc["author_id"],
                "label": None,
                "content": content,
                **new_pins(None),
            }
        )
    except Exception:
        await _unclaim(db, series_id, claimed)
        await db.series.delete_one({"_id": series_id})
        raise
    return await _editor(db, doc)


@router.get("/{series_id}", response_model=SeriesEditorOut)
async def get_series(
    series_id: str,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    """The latest version, for the series editor."""
    user_id, role = current_user
    series = await _load(db, series_id)
    rules.check_may_edit(series, user_id, role)
    return await _editor(db, series)


@router.put("/{series_id}/content", response_model=SeriesSavedOut)
async def save_series(
    series_id: str,
    body: SeriesSave,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    """Save a new version (SER-6, SER-7). Allowed in every status: like a
    tutorial's save, it never moves the version under review, approved or
    published (ADR-0009)."""
    user_id, role = current_user
    series = await _load(db, series_id)
    rules.check_may_edit(series, user_id, role)
    if series.get("status") == "archived":
        raise Problem(
            "invalid-transition",
            "This series is archived and can't be changed",
            current_status="archived",
            allowed_actions=[],
        )
    latest = await _latest(db, series["_id"])
    latest_number = latest["version_number"] if latest else 0
    if body.base_version_number != latest_number:
        raise Problem(
            "edited-meanwhile",
            "Someone saved this series meanwhile; reload it and make your changes again",
        )
    content = await _snapshot_content(
        db,
        body.content,
        str(series["_id"]),
        user_id,
        role,
        latest and latest["content"],
    )
    claimed = await _claim(
        db, series["_id"], [str(i["tutorial_id"]) for i in content["items"]]
    )
    # Archiving sets the status, then gives the tutorials back: a claim made
    # after that would be kept for good, so check again and undo it.
    now_status = (
        await db.series.find_one({"_id": series["_id"]}, {"status": 1}) or {}
    ).get("status")
    if now_status == "archived":
        await db.tutorials.update_many(
            {"series_id": series["_id"]}, {"$set": {"series_id": None}}
        )
        raise Problem(
            "invalid-transition",
            "This series is archived and can't be changed",
            current_status="archived",
            allowed_actions=[],
        )
    try:
        result = await db.series_versions.insert_one(
            {
                "series_id": series["_id"],
                "version_number": latest_number + 1,
                "created_at": _now(),
                "created_by": reference(user_id),
                "label": body.label,
                "content": content,
                **new_pins(body.label),
            }
        )
    except DuplicateKeyError as exc:
        await _unclaim(db, series["_id"], claimed)
        raise Problem(
            "edited-meanwhile",
            "Someone saved this series meanwhile; reload it and make your changes again",
        ) from exc
    await db.series.update_one({"_id": series["_id"]}, {"$set": {"updated_at": _now()}})
    await _release_unlisted(db, series)
    return {"version_id": str(result.inserted_id), "version_number": latest_number + 1}


@router.get("/{series_id}/versions", response_model=Page[SeriesVersionOut])
async def list_versions(
    series_id: str,
    paging: Paging = Depends(),
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    user_id, role = current_user
    series = await _load(db, series_id)
    rules.check_may_edit(series, user_id, role)
    docs, total = await paging.find(
        db.series_versions,
        {"series_id": series["_id"]},
        [("version_number", -1)],
        {"content": 0},
    )
    versions = [
        {
            "id": str(v["_id"]),
            "version_number": v["version_number"],
            "created_at": v["created_at"],
            "created_by": _str(v.get("created_by")),
            "label": v.get("label"),
        }
        for v in docs
    ]
    return paging.answer(versions, total)


@router.get("/{series_id}/preview", response_model=PublicSeries)
async def preview(
    series_id: str,
    version: str = Query(default="latest", max_length=24),
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    """A version as readers would see it: `latest`, `review`, `approved`,
    `published` or a version's ID. Editors review the series with it (SER-10)."""
    user_id, role = current_user
    series = await _load(db, series_id)
    rules.check_may_edit(series, user_id, role)
    wf = series.get("workflow") or {}
    named = {
        "review": wf.get("review_version_id"),
        "approved": wf.get("approved_version_id"),
        "published": series.get("published_version_id"),
    }
    if version == "latest":
        doc = await _latest(db, series["_id"])
    elif version in named:
        doc = await _version(db, series["_id"], named[version])
    else:
        doc = await _version(db, series["_id"], oid(version))
    if not doc:
        raise HTTPException(status_code=404, detail="No such version of this series")
    return await _public(db, series, doc, preview=True)


# ── Workflow (SER-8, SER-10) ─────────────────────────────────────────────────


_RECORDED_AS: dict[str, Action] = {
    "submit": "series.submit",
    "withdraw": "series.withdraw",
    "request-changes": "series.request_changes",
    "approve": "series.approve",
    "publish": "series.publish",
    "unpublish": "series.unpublish",
    "archive": "series.archive",
    "unarchive": "series.unarchive",
}


async def _title(db, series: dict) -> str:
    """For the audit log: a series' title is in its versions."""
    latest = await _latest(db, series["_id"])
    return (latest["content"].get("title") if latest else None) or ""


async def _apply(
    db,
    series: dict,
    action: str,
    current_user: tuple[str, str],
    version: Version,
    set_fields: dict | None = None,
    unset_fields: list[str] | None = None,
) -> dict:
    """Move to the action's status, only if nobody moved the series first, and
    record who did it, to which version (Data Schema 5.18)."""
    _, to_status = VALID_TRANSITIONS[action]
    update: dict = {
        "$set": {"status": to_status, "updated_at": _now(), **(set_fields or {})}
    }
    if unset_fields:
        update["$unset"] = {f: "" for f in unset_fields}
    result = await db.series.find_one_and_update(
        {"_id": series["_id"], "status": series["status"]},
        update,
        return_document=ReturnDocument.AFTER,
    )
    if result is None:
        raise Problem(
            "edited-meanwhile", "The series changed meanwhile; reload and try again"
        )
    await record(
        db,
        current_user,
        _RECORDED_AS[action],
        series["_id"],
        name=await _title(db, series),
        from_status=series["status"],
        to_status=to_status,
        **version,
    )
    return result


_PINS = [
    "workflow.review_version_id",
    "workflow.review_version_number",
    "workflow.approved_version_id",
    "workflow.approved_version_number",
]


async def _listing_for(db, version: dict) -> dict:
    return rules.listing(
        version["content"], await _track(db, version["content"].get("track_id"))
    )


@router.post("/{series_id}/submit", response_model=SeriesWorkflowOut)
async def submit(
    series_id: str, current_user: tuple = Depends(get_current_user), db=Depends(get_db)
):
    user_id, role = current_user
    series = await _load(db, series_id)
    gone = role == "admin" and await author_gone(db, series)
    rules.check_transition("submit", series, user_id, role, gone)
    latest = await _latest(db, series["_id"])
    if not latest:
        raise Problem("conflict", "Save the series before submitting it for review")
    rules.check_ready_for_review(latest["content"])
    if taken := await _take_back(db, series["_id"], latest["content"]):
        names = ", ".join(f"“{title}”" for title in taken)
        raise Problem(
            "conflict",
            f"In another series by now: {names}. Take it out and save, then submit.",
        )
    if not await pin(db, "series_versions", latest["_id"], "review"):
        raise version_gone("series")
    result = await _apply(
        db,
        series,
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
    return _workflow_out(result)


@router.post("/{series_id}/withdraw", response_model=SeriesWorkflowOut)
async def withdraw(
    series_id: str, current_user: tuple = Depends(get_current_user), db=Depends(get_db)
):
    """The author takes back what they submitted, before anyone approves it."""
    user_id, role = current_user
    series = await _load(db, series_id)
    rules.check_transition("withdraw", series, user_id, role)
    wf = series.get("workflow") or {}
    result = await _apply(
        db,
        series,
        "withdraw",
        current_user,
        version_details(wf.get("review_version_id"), wf.get("review_version_number")),
        {"workflow.withdrawn_at": _now()},
        _PINS,
    )
    await _release_unlisted(db, result)
    return _workflow_out(result)


@router.post("/{series_id}/request-changes", response_model=SeriesWorkflowOut)
async def request_changes(
    series_id: str, current_user: tuple = Depends(get_current_user), db=Depends(get_db)
):
    user_id, role = current_user
    series = await _load(db, series_id)
    rules.check_transition("request-changes", series, user_id, role)
    wf = series.get("workflow") or {}
    result = await _apply(
        db,
        series,
        "request-changes",
        current_user,
        version_details(wf.get("review_version_id"), wf.get("review_version_number")),
        {
            "workflow.changes_requested_at": _now(),
            "workflow.changes_requested_by": reference(user_id),
        },
        _PINS,
    )
    await _release_unlisted(db, result)
    return _workflow_out(result)


@router.post("/{series_id}/approve", response_model=SeriesWorkflowOut)
async def approve(
    series_id: str, current_user: tuple = Depends(get_current_user), db=Depends(get_db)
):
    """Approves the series page only: no tutorial in it is published (SER-8, SER-9)."""
    user_id, role = current_user
    series = await _load(db, series_id)
    rules.check_transition("approve", series, user_id, role)
    wf = series.get("workflow") or {}
    if not wf.get("review_version_id") or not await pin(
        db, "series_versions", wf["review_version_id"], "approved"
    ):
        raise Problem(
            "invalid-transition",
            "No version is pinned for review; request changes and submit again",
        )
    own = await approves_own(db, "series", series, user_id, role)
    result = await _apply(
        db,
        series,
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
        log.warning("own_series_approved", series_id=series_id, admin_id=user_id)
    return _workflow_out(result)


@router.post("/{series_id}/publish", response_model=SeriesWorkflowOut)
async def publish(
    series_id: str, current_user: tuple = Depends(get_current_user), db=Depends(get_db)
):
    """Readers get the approved version from now on. Its tutorials that aren't
    published yet show as "coming soon" (SER-5)."""
    user_id, role = current_user
    series = await _load(db, series_id)
    rules.check_transition("publish", series, user_id, role)
    version = await _version(
        db, series["_id"], (series.get("workflow") or {}).get("approved_version_id")
    )
    if not version or not await pin(db, "series_versions", version["_id"], "published"):
        raise Problem(
            "invalid-transition",
            "No approved version to publish; request changes and submit again",
        )
    result = await _apply(
        db,
        series,
        "publish",
        current_user,
        version_details(version["_id"], version["version_number"]),
        {
            "published_version_id": version["_id"],
            "published_at": _now(),
            "workflow.published_by": reference(user_id),
            "listing": await _listing_for(db, version),
        },
    )
    await _release_unlisted(db, result)
    return _workflow_out(result)


@router.post("/{series_id}/unpublish", response_model=SeriesWorkflowOut)
async def unpublish(
    series_id: str, current_user: tuple = Depends(get_current_user), db=Depends(get_db)
):
    user_id, role = current_user
    series = await _load(db, series_id)
    rules.check_transition("unpublish", series, user_id, role)
    published = await _version(db, series["_id"], series.get("published_version_id"))
    result = await _apply(
        db,
        series,
        "unpublish",
        current_user,
        version_details(published["_id"], published["version_number"])
        if published
        else {},
        None,
        _PINS,
    )
    await _release_unlisted(db, result)
    return _workflow_out(result)


@router.post("/{series_id}/push-live", response_model=SeriesWorkflowOut)
async def push_live(
    series_id: str,
    body: PushLiveIn,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    """Publish a newer version of a published series page without a new
    review (as PRD PUB-5 for tutorials): editors and admins, naming the
    version they previewed."""
    user_id, role = current_user
    if role not in EDITOR_ROLES:
        raise HTTPException(status_code=403)
    series = await _load(db, series_id)
    if series.get("status") != "published":
        raise refused_transition("Series", "push-live", series, user_id, role)
    version = await _version(db, series["_id"], oid(body.version_id))
    if not version:
        raise HTTPException(
            status_code=422, detail="That version doesn't belong to this series"
        )
    # Only the latest version: its tutorials are all claimed by this series,
    # whereas an older one may list a tutorial since given to another series.
    latest = await _latest(db, series["_id"])
    if not latest or latest["_id"] != version["_id"]:
        raise Problem(
            "edited-meanwhile",
            "Only the latest saved version can be pushed live; reload and preview it first",
        )
    rules.check_ready_for_review(version["content"])
    if not await pin(db, "series_versions", version["_id"], "published"):
        raise version_gone("series")
    result = await db.series.find_one_and_update(
        {"_id": series["_id"], "status": "published"},
        {
            "$set": {
                "published_version_id": version["_id"],
                "updated_at": _now(),
                "listing": await _listing_for(db, version),
                "workflow.pushed_live_by": reference(user_id),
                "workflow.pushed_live_at": _now(),
            }
        },
        return_document=ReturnDocument.AFTER,
    )
    if result is None:
        raise Problem(
            "edited-meanwhile", "The series changed meanwhile; reload and try again"
        )
    await record(
        db,
        current_user,
        "series.push_live",
        series["_id"],
        name=version["content"].get("title") or "",
        from_status="published",
        to_status="published",
        **version_details(version["_id"], version["version_number"]),
    )
    await _release_unlisted(db, result)
    return _workflow_out(result)


@router.post("/{series_id}/archive", response_model=SeriesWorkflowOut)
async def archive(
    series_id: str, current_user: tuple = Depends(get_current_user), db=Depends(get_db)
):
    user_id, role = current_user
    series = await _load(db, series_id)
    rules.check_transition("archive", series, user_id, role)
    result = await _apply(
        db,
        series,
        "archive",
        current_user,
        {},
        {"workflow.archived_by": reference(user_id), "workflow.archived_at": _now()},
    )
    # The tutorials are free to join another series meanwhile.
    await db.tutorials.update_many(
        {"series_id": series["_id"]}, {"$set": {"series_id": None}}
    )
    return _workflow_out(result)


@router.post("/{series_id}/unarchive", response_model=SeriesWorkflowOut)
async def unarchive(
    series_id: str, current_user: tuple = Depends(get_current_user), db=Depends(get_db)
):
    """Back to draft. Its tutorials come back too, but for those that joined
    another series meanwhile: submitting names them."""
    user_id, role = current_user
    series = await _load(db, series_id)
    rules.check_transition("unarchive", series, user_id, role)
    result = await _apply(
        db,
        series,
        "unarchive",
        current_user,
        {},
        {
            "workflow.unarchived_by": reference(user_id),
            "workflow.unarchived_at": _now(),
        },
        _PINS,
    )
    if latest := await _latest(db, series["_id"]):
        await _take_back(db, series["_id"], latest["content"])
    return _workflow_out(result)


@router.delete("/{series_id}", status_code=204)
async def delete_series(
    series_id: str, current_user: tuple = Depends(get_current_user), db=Depends(get_db)
):
    """Admins only, and only an archived series. Its tutorials stay, out of any
    series; they aren't changed otherwise."""
    user_id, role = current_user
    if role != "admin":
        raise HTTPException(status_code=403)
    series = await _load(db, series_id)
    if series["status"] != "archived":
        raise refused_transition("Series", "delete", series, user_id, role)
    title = await _title(db, series)
    # What belongs to it first: if this stops part way, deleting it again
    # finishes the work.
    await db.tutorials.update_many(
        {"series_id": series["_id"]}, {"$set": {"series_id": None}}
    )
    await db.series_versions.delete_many({"series_id": series["_id"]})
    result = await db.series.delete_one({"_id": series["_id"]})
    if not result.deleted_count:
        raise HTTPException(status_code=404)  # by another request, a moment ago
    await record(
        db,
        current_user,
        "series.delete",
        series["_id"],
        name=title,
        from_status="archived",
    )
    # A save that was under way when it went
    await db.series_versions.delete_many({"series_id": series["_id"]})
