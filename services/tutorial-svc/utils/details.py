"""Rules for changing a tutorial's details (PRD BLD-1 and PUB-4, TPF-1).

Details aren't versioned, and neither are the tutorial's fonts: a change on a published tutorial reaches readers at
once. So authors change them while the tutorial is a draft, and from submission
on only editors and admins do, as with push-live. The address can change until
the first publication and is fixed from then on, even after an unpublish: the
shop, bookmarks and other sites link to it.
"""

import re

from fastapi import HTTPException

from models.details import TutorialUpdate
from techlearn_common.problems import Problem
from utils.access import EDITOR_ROLES
from utils.slug import MAX_SLUG_LENGTH

SLUG = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")


def field_error(status: int, field: str, message: str) -> HTTPException:
    """An error about one field: a value that is taken, or one that isn't valid."""
    if status == 409:
        return Problem("already-exists", message, field=field)
    return Problem(
        "validation-failed",
        message,
        errors=[{"pointer": f"#/{field}", "detail": message}],
    )


def check_may_change_details(tutorial: dict, role: str) -> None:
    """The caller has already passed can_edit()."""
    if role not in EDITOR_ROLES and tutorial.get("status") != "draft":
        raise HTTPException(
            status_code=403,
            detail="Only editors and admins can change the details and fonts once a tutorial has been submitted",
        )


def was_published(tutorial: dict) -> bool:
    return bool(
        tutorial.get("status") == "published"
        or tutorial.get("published_at")
        or tutorial.get("published_version_id")
    )


async def resolve_track(db, name: str, current: str = "") -> tuple[str, object]:
    """The track's name as admins wrote it, and its ID (decision C-2).

    The ID links the tutorial to its track, so renaming the track keeps the
    link; the name (`category`) is the copy that lists, the Learn page and
    search show and filter on, and a rename rewrites it. A name that isn't a
    track is kept, with no ID, only if the tutorial already has it (older
    tutorials have free text)."""
    if not name:
        return "", None
    tracks = await db.tracks.find({}, {"name": 1}).to_list(length=None)
    for track in tracks:
        # Requests are trimmed; a stored name may have spaces around it. The
        # name is stored exactly as the track has it.
        if track["name"].strip().lower() == name.lower():
            return track["name"], track.get("_id")
    if name == current.strip():
        return current, None
    raise field_error(422, "category", "Choose one of the tracks in the list")


async def details_update(db, tutorial: dict, body: TutorialUpdate) -> dict:
    """The `$set` for the fields sent that differ from what is stored."""
    sent = body.model_dump(exclude_unset=True)
    update: dict = {}

    for field, empty in (
        ("title", ""),
        ("subtitle", ""),
        ("description", ""),
        ("tags", []),
    ):
        if field in sent:
            update[field] = empty if sent[field] is None else sent[field]

    if "category" in sent:
        update["category"], update["track_id"] = await resolve_track(
            db, sent["category"] or "", tutorial.get("category") or ""
        )

    if "slug" in sent and sent["slug"] != tutorial.get("slug"):
        if was_published(tutorial):
            raise field_error(
                409,
                "slug",
                "The address can't change after the tutorial has been published",
            )
        if len(sent["slug"]) > MAX_SLUG_LENGTH:
            raise field_error(422, "slug", f"Use at most {MAX_SLUG_LENGTH} characters")
        if not SLUG.fullmatch(sent["slug"]):
            raise field_error(
                422,
                "slug",
                "Use small letters, digits and single hyphens, such as weather-station",
            )
        if await db.tutorials.find_one({"slug": sent["slug"]}, {"_id": 1}):
            raise field_error(409, "slug", "Another tutorial already has this address")
        update["slug"] = sent["slug"]

    # One metadata field at a time, so the others are kept.
    metadata = sent.get("metadata") or {}
    if isinstance(tutorial.get("metadata"), dict):
        update.update({f"metadata.{k}": v for k, v in metadata.items()})
    elif metadata:
        update["metadata"] = metadata

    return update
