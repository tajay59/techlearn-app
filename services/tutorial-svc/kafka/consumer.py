"""Turns workflow and video events into in-app notifications, and removes a
deleted person's progress, notifications and editing locks. Runs through the shared consumer
(retries, dead letters, starts without waiting for Kafka).

The shared consumer drops an event that comes again. If the service stops just
after handling one, it can still see it twice: a notification is then stored
twice, and nothing else here is affected.

Deleting a tutorial deletes the notifications about it (DATA_SCHEMA 13.4), so
an event about a tutorial that is gone stores and sends nothing, and one
stored while the tutorial was being deleted is taken back. The same goes for
a recipient whose account is gone (13.3): a tutorial keeps its author's ID.
"""

from datetime import UTC, datetime

from bson import ObjectId

from config import settings
from db.mongodb import get_db
from db.redis import get_redis
from routers.locks import release_locks_of
from techlearn_common.consumer import EventConsumer
from techlearn_common.mongo import either_form
from websockets.hub import close_sessions, send_to_role, send_to_user

TOPICS = [
    "user.deleted",
    "session.ended",
    "tutorial.submitted",
    "tutorial.approved",
    "tutorial.published",
    "tutorial.unpublished",
    "asset.ready",
    "asset.failed",
]


async def _dispatch(topic: str, payload: dict) -> None:
    handler = _HANDLERS.get(topic)
    if handler:
        await handler(payload)


def _now() -> str:
    return datetime.now(UTC).isoformat()


async def _tutorial(tutorial_id: str, projection: dict) -> dict | None:
    if not tutorial_id or not ObjectId.is_valid(tutorial_id):
        return None
    return await get_db().tutorials.find_one({"_id": ObjectId(tutorial_id)}, projection)


async def _handle_user_deleted(payload: dict):
    """Remove what belongs to the person (DATA_SCHEMA 13.3, D-2). Their
    tutorials, versions and series stay as they are: readers keep them, and
    PRD PLT-7 promises it. Safe to repeat."""
    db, user_id = get_db(), payload["user_id"]
    await db.progress.delete_many({"user_id": either_form(user_id)})
    await db.poll_votes.delete_many({"user_id": either_form(user_id)})
    await db.notifications.delete_many({"user_id": either_form(user_id)})
    await release_locks_of(get_redis(), user_id)


async def _handle_session_ended(payload: dict):
    """Close the WebSockets of a session that ended (ADR-0030)."""
    await close_sessions(payload["user_id"], payload.get("session_id"))


async def _notify_roles(roles: list[str], notification: dict) -> None:
    for role in roles:
        await send_to_role(role, notification)
    await _store_notification_for_roles(roles, notification)


async def _notify_user(user_id: str, notification: dict) -> None:
    await send_to_user(user_id, notification)
    await _store_notification(user_id, notification)


async def _handle_submitted(payload: dict):
    """Author submitted → notify all editors and admins."""
    tutorial_id = payload.get("tutorial_id", "")
    tutorial = await _tutorial(tutorial_id, {"title": 1})
    if not tutorial:
        return
    await _notify_roles(
        ["editor", "admin"],
        {
            "type": "workflow",
            "event": "submitted",
            "tutorial_id": tutorial_id,
            "message": f'"{tutorial["title"]}" has been submitted for review.',
            "created_at": _now(),
        },
    )


async def _handle_approved(payload: dict):
    """Editor approved → notify all admins."""
    tutorial_id = payload.get("tutorial_id", "")
    tutorial = await _tutorial(tutorial_id, {"title": 1})
    if not tutorial:
        return
    await _notify_roles(
        ["admin"],
        {
            "type": "workflow",
            "event": "approved",
            "tutorial_id": tutorial_id,
            "message": f'"{tutorial["title"]}" has been approved and is ready to publish.',
            "created_at": _now(),
        },
    )


async def _handle_published(payload: dict):
    """Published or pushed live → notify the tutorial's author."""
    tutorial_id = payload.get("tutorial_id", "")
    tutorial = await _tutorial(tutorial_id, {"title": 1, "author_id": 1})
    if not tutorial:
        return
    await _notify_user(
        str(tutorial["author_id"]),
        {
            "type": "workflow",
            "event": "published",
            "tutorial_id": tutorial_id,
            "message": f'"{tutorial["title"]}" has been published!',
            "created_at": _now(),
        },
    )


async def _handle_unpublished(payload: dict):
    """Admin unpublished → notify the tutorial's author."""
    tutorial_id = payload.get("tutorial_id", "")
    tutorial = await _tutorial(tutorial_id, {"title": 1, "author_id": 1})
    if not tutorial:
        return
    await _notify_user(
        str(tutorial["author_id"]),
        {
            "type": "workflow",
            "event": "unpublished",
            "tutorial_id": tutorial_id,
            "message": f'"{tutorial["title"]}" has been unpublished.',
            "created_at": _now(),
        },
    )


async def _handle_asset_ready(payload: dict):
    """Video transcoding complete → notify the uploader."""
    user_id = payload.get("uploaded_by")
    if user_id:
        await _notify_user(
            user_id,
            {
                "type": "asset",
                "event": "transcode_ready",
                "tutorial_id": None,
                "message": "Your video has finished processing and is ready to use.",
                "created_at": _now(),
            },
        )


async def _handle_asset_failed(payload: dict):
    """Video transcoding failed → notify the uploader."""
    user_id = payload.get("uploaded_by")
    if user_id:
        await _notify_user(
            user_id,
            {
                "type": "asset",
                "event": "transcode_failed",
                "tutorial_id": None,
                "message": "Video processing failed. Please try uploading again.",
                "created_at": _now(),
            },
        )


async def _take_back_if_tutorial_gone(
    tutorial_id: str | None, inserted_ids: list
) -> None:
    """The tutorial is looked up again after storing, not only before: if it
    is still there now, its delete comes later and removes these with the
    rest; if it went meanwhile, these are removed here."""
    if not tutorial_id or not inserted_ids or await _tutorial(tutorial_id, {"_id": 1}):
        return
    await get_db().notifications.delete_many({"_id": {"$in": inserted_ids}})


async def _take_back_if_people_gone(inserted: dict) -> None:
    """`inserted` maps each notification's ID to its recipient. Looked up after
    storing, for the reason above: an account still there now is deleted later,
    and its user.deleted event removes these with the rest."""
    ids = [ObjectId(u) for u in inserted.values() if ObjectId.is_valid(u)]
    db = get_db()
    there = {
        str(user["_id"])
        for user in await db.users.find(
            {"_id": {"$in": ids}, "deleted_at": None}, {"_id": 1}
        ).to_list(length=None)
    }
    gone = [_id for _id, user_id in inserted.items() if user_id not in there]
    if gone:
        await db.notifications.delete_many({"_id": {"$in": gone}})


async def _store_notification(user_id: str, payload: dict):
    result = await get_db().notifications.insert_one(
        {
            "user_id": user_id,
            "message": payload["message"],
            "event": payload.get("event"),
            "tutorial_id": payload.get("tutorial_id"),
            "read": False,
            "created_at": datetime.now(UTC),
        }
    )
    await _take_back_if_tutorial_gone(payload.get("tutorial_id"), [result.inserted_id])
    await _take_back_if_people_gone({result.inserted_id: user_id})


async def _store_notification_for_roles(roles: list[str], payload: dict):
    db = get_db()
    users = await db.users.find(
        {"role": {"$in": roles}, "is_active": True}, {"_id": 1}
    ).to_list(length=None)
    if not users:
        return
    now = datetime.now(UTC)
    result = await db.notifications.insert_many(
        [
            {
                "user_id": str(u["_id"]),
                "message": payload["message"],
                "event": payload.get("event"),
                "tutorial_id": payload.get("tutorial_id"),
                "read": False,
                "created_at": now,
            }
            for u in users
        ]
    )
    await _take_back_if_tutorial_gone(payload.get("tutorial_id"), result.inserted_ids)
    await _take_back_if_people_gone(
        {
            _id: str(user["_id"])
            for _id, user in zip(result.inserted_ids, users, strict=True)
        }
    )


_HANDLERS = {
    "user.deleted": _handle_user_deleted,
    "session.ended": _handle_session_ended,
    "tutorial.submitted": _handle_submitted,
    "tutorial.approved": _handle_approved,
    "tutorial.published": _handle_published,
    "tutorial.unpublished": _handle_unpublished,
    "asset.ready": _handle_asset_ready,
    "asset.failed": _handle_asset_failed,
}


events = EventConsumer(
    settings.kafka_bootstrap_servers,
    get_db,
    "tutorial-svc",
    TOPICS,
    _dispatch,
    username=settings.kafka_username,
    password=settings.kafka_password,
)
start = events.start
stop = events.stop
