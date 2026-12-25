# pyright: strict
"""The shape of the documents in each collection, as MongoDB schemas
(DATA_SCHEMA section 5, decision D-8).

Each service gives its own collections their schema at start-up, with
`apply_schemas`. In this release MongoDB only warns, in its log, about a write
that doesn't fit. `scripts/data/check_documents.py` lists the documents in a
database that don't fit; once it finds none, a later release can refuse them.

- A schema names the fields that every document has, and the type of each field
  it knows. Other fields are allowed: the previous release may still write some
  that are no longer listed here.
- What's inside a page tree, an event or a person's editor preferences isn't
  checked here (`page_tree.py` and the models do that).
- A warning in MongoDB's log holds the whole document. The collections with
  sign-in data or addresses (`private`) therefore get no schema while MongoDB
  only warns. The script checks those too, and prints none of their contents.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import structlog
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import CollectionInvalid, OperationFailure, PyMongoError

log = structlog.get_logger()

type Shape = dict[str, Any]

LEVEL = "moderate"  # a document that already breaks the rules can still change
ACTION = "warn"  # "error" once check_documents.py finds nothing to report

UNAUTHORIZED, NAMESPACE_EXISTS = 13, 48


def _type(*names: str) -> Shape:
    return {"bsonType": names[0] if len(names) == 1 else list(names)}


def _one_of(*values: str | None) -> Shape:
    return {"enum": list(values)}


def _list_of(items: Shape, **limits: int) -> Shape:
    return {"bsonType": "array", "items": items, **limits}


def _object(required: str = "", /, **properties: Shape) -> Shape:
    shape: Shape = {"bsonType": "object", "properties": properties}
    return {**shape, "required": required.split()} if required else shape


TEXT, TEXT_OR_NULL = _type("string"), _type("string", "null")
DATE, DATE_OR_NULL = _type("date"), _type("date", "null")
WHOLE, WHOLE_OR_NULL = _type("int", "long"), _type("int", "long", "null")
NUMBER = _type("int", "long", "double")
YES_NO = _type("bool")
ID, ID_OR_NULL = _type("objectId"), _type("objectId", "null")
ANY_OBJECT = _type("object")
TEXTS = _list_of(TEXT)

# References to people and tutorials that the previous release reads only as
# text. This release writes text and reads both; the next one writes ObjectIds.
MOVING, MOVING_OR_NULL = (
    _type("objectId", "string"),
    _type("objectId", "string", "null"),
)

UUID: Shape = {
    "bsonType": "string",
    "pattern": "^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$",
}
SHA_256: Shape = {"bsonType": "string", "pattern": "^[0-9a-f]{64}$"}
PERCENT: Shape = {**NUMBER, "minimum": 0, "maximum": 100}
SHARE: Shape = {**NUMBER, "minimum": 0, "maximum": 1}

STATUS = _one_of("draft", "in_review", "approved", "published", "archived")
PINS = _list_of(_one_of("label", "review", "approved", "published"))


@dataclass(frozen=True)
class Collection:
    owner: str  # the service that sets the schema; "" for the shared ones
    required: str
    fields: Mapping[str, Shape]
    private: bool = False
    # Fields that are enough by themselves, for a document of another kind.
    or_required: str = ""

    @property
    def schema(self) -> Shape:
        shape: Shape = {"bsonType": "object", "properties": dict(self.fields)}
        required = self.required.split()
        if self.or_required:
            other = self.or_required.split()
            shape["anyOf"] = [{"required": required}, {"required": other}]
        else:
            shape["required"] = required
        return shape


# tutorials.workflow and series.workflow: the latest event of each kind.
WORKFLOW = _object(
    submitted_at=DATE,
    submitted_by=MOVING,
    changes_requested_at=DATE,
    changes_requested_by=MOVING,
    review_version_id=ID,
    review_version_number=WHOLE,
    approved_at=DATE,
    approved_by=MOVING,
    approved_version_id=ID,
    approved_version_number=WHOLE,
    published_by=MOVING,
    pushed_live_at=DATE,
    pushed_live_by=MOVING,
    archived_at=DATE,
    archived_by=MOVING,
)

COLLECTIONS: dict[str, Collection] = {
    "users": Collection(
        "user-svc",
        "username email hashed_password full_name role is_active created_at",
        {
            "_id": ID,
            "username": TEXT,
            "email": TEXT,
            "hashed_password": TEXT,
            "full_name": TEXT,
            "role": _one_of("admin", "author", "editor", "viewer", "student"),
            "is_active": YES_NO,
            "invite_status": _one_of("pending", "active", "disabled"),
            "invite_token_hash": SHA_256,
            "invite_expires_at": DATE,
            "activated_at": DATE,
            "created_at": DATE,
            "last_login": DATE_OR_NULL,
            "age_confirmed_at": DATE,
            "updated_at": DATE,
            "editor_prefs": ANY_OBJECT,
            "mfa": _object(
                "totp_secret_enc enrolled_at last_step recovery_codes",
                totp_secret_enc=TEXT,
                enrolled_at=DATE,
                last_step=WHOLE,
                recovery_codes=_list_of(
                    _object("hash used_at", hash=TEXT, used_at=DATE_OR_NULL)
                ),
            ),
            "deleted_at": DATE,
            "deletion": ANY_OBJECT,
        },
        private=True,
        or_required="full_name deleted_at",  # what is kept of a deleted account
    ),
    "sessions": Collection(
        "auth-svc",
        "user_id family_hash token_hash previous_hash rotation_salt created_at"
        " last_used expires_at device ended_at end_reason",
        {
            "_id": TEXT,
            "user_id": MOVING,
            "family_hash": SHA_256,
            "token_hash": SHA_256,
            "previous_hash": TEXT_OR_NULL,
            "rotation_salt": TEXT,
            "created_at": DATE,
            "last_used": DATE,
            "expires_at": DATE,
            "device": TEXT,
            "ended_at": DATE_OR_NULL,
            "end_reason": TEXT_OR_NULL,
            "second_factor": YES_NO,
        },
        private=True,
    ),
    "tutorials": Collection(
        "tutorial-svc",
        "slug title subtitle description category tags author_id status"
        " published_version_id search_text created_at updated_at interactivity_rules",
        {
            "_id": ID,
            "slug": TEXT,
            "title": TEXT,
            "subtitle": TEXT,
            "description": TEXT,
            "category": TEXT,
            "tags": TEXTS,
            "author_id": MOVING,
            "status": STATUS,
            "published_version_id": ID_OR_NULL,
            "published_at": DATE_OR_NULL,
            "search_text": TEXT,
            "created_at": DATE,
            "updated_at": DATE,
            "metadata": _object(
                difficulty=TEXT_OR_NULL,
                read_time_minutes=WHOLE_OR_NULL,
                seo_title=TEXT_OR_NULL,
                seo_description=TEXT_OR_NULL,
            ),
            "theme": _object(heading_font=TEXT_OR_NULL, body_font=TEXT_OR_NULL),
            "workflow": WORKFLOW,
            "interactivity_rules": _type("array"),
            "track_id": ID_OR_NULL,
            "series_id": ID_OR_NULL,
        },
    ),
    "versions": Collection(
        "tutorial-svc",
        "tutorial_id version_number created_at created_by label type page_tree",
        {
            "_id": ID,
            "tutorial_id": ID,
            "version_number": WHOLE,
            "created_at": DATE,
            "created_by": MOVING,
            "label": TEXT_OR_NULL,
            "type": _one_of("manual", "autosave"),
            "page_tree": ANY_OBJECT,
            "pinned_by": PINS,
            "pins_tracked": YES_NO,
        },
    ),
    "tracks": Collection(
        "tutorial-svc",
        "name slug color description order created_at updated_at",
        {
            "_id": ID,
            "name": TEXT,
            "slug": TEXT,
            "color": TEXT,
            "description": TEXT,
            "order": WHOLE,
            "created_at": DATE,
            "updated_at": DATE,
        },
    ),
    "progress": Collection(
        "tutorial-svc",
        "user_id tutorial_id read_percentage started_at last_accessed completed",
        {
            "_id": ID,
            "user_id": ID,
            "tutorial_id": ID,
            "read_percentage": PERCENT,
            "last_block_id": TEXT_OR_NULL,
            "time_spent_seconds": {**NUMBER, "minimum": 0},
            "started_at": DATE,
            "last_accessed": DATE,
            "completed": YES_NO,
            "completed_at": DATE_OR_NULL,
            "quiz_results": _list_of(
                _object(
                    "quiz_block_id score max_score passed attempts last_attempt",
                    quiz_block_id=TEXT,
                    score=NUMBER,
                    max_score=NUMBER,
                    passed=YES_NO,
                    attempts=WHOLE,
                    last_attempt=DATE,
                )
            ),
            "flashcard_results": _list_of(
                _object(
                    "block_id known learning updated_at",
                    block_id=TEXT,
                    known=TEXTS,
                    learning=TEXTS,
                    updated_at=DATE,
                )
            ),
            "procedure_results": _list_of(
                _object(
                    "block_id checked updated_at",
                    block_id=TEXT,
                    checked=TEXTS,
                    updated_at=DATE,
                )
            ),
        },
    ),
    "poll_votes": Collection(
        "tutorial-svc",
        "tutorial_id block_id user_id option_ids created_at",
        {
            "_id": ID,
            "tutorial_id": ID,
            "block_id": TEXT,
            "user_id": ID,
            "option_ids": _list_of(TEXT, minItems=1),
            "created_at": DATE,
        },
    ),
    "notifications": Collection(
        "tutorial-svc",
        "user_id event message tutorial_id read created_at",
        {
            "_id": ID,
            "user_id": MOVING,
            "event": TEXT,
            "message": TEXT,
            "tutorial_id": MOVING_OR_NULL,
            "read": YES_NO,
            "created_at": DATE,
        },
    ),
    "series": Collection(
        "tutorial-svc",
        "slug author_id status published_version_id published_at workflow listing"
        " created_at updated_at",
        {
            "_id": ID,
            "slug": TEXT,
            "author_id": ID,
            "status": STATUS,
            "published_version_id": ID_OR_NULL,
            "published_at": DATE_OR_NULL,
            "workflow": WORKFLOW,
            "listing": _type("object", "null"),
            "created_at": DATE,
            "updated_at": DATE,
        },
    ),
    "series_versions": Collection(
        "tutorial-svc",
        "series_id version_number created_at created_by label pinned_by content",
        {
            "_id": ID,
            "series_id": ID,
            "version_number": WHOLE,
            "created_at": DATE,
            "created_by": ID,
            "label": TEXT_OR_NULL,
            "pinned_by": PINS,
            "pins_tracked": YES_NO,
            "content": _object(
                "title summary what_you_build cover_asset_id difficulty track_id items",
                title=TEXT,
                summary=TEXT,
                what_you_build=TEXT,
                cover_asset_id=TEXT_OR_NULL,
                difficulty=TEXT_OR_NULL,
                track_id=ID_OR_NULL,
                items=_list_of(
                    _object("tutorial_id title", tutorial_id=ID, title=TEXT)
                ),
            ),
        },
    ),
    "audit_log": Collection(
        "tutorial-svc",
        "at actor_id actor_role action target_type target_id",
        {
            "_id": ID,
            "at": DATE,
            "actor_id": ID_OR_NULL,
            "actor_role": TEXT,
            "action": TEXT,
            "target_type": TEXT,
            "target_id": TEXT,
            "details": ANY_OBJECT,
        },
    ),
    "simulation_sites": Collection(
        "tutorial-svc",
        "sites updated_at updated_by",
        {
            "_id": _one_of("allow_list"),
            "sites": _list_of(TEXT, maxItems=100),
            "updated_at": DATE,
            "updated_by": MOVING,
        },
    ),
    "scheduled_jobs": Collection(
        "tutorial-svc",
        "next_run_at",
        {
            "_id": TEXT,
            "next_run_at": DATE,
            "last_started_at": DATE,
            "last_finished_at": DATE,
            "last_result": ANY_OBJECT,
        },
    ),
    "assets": Collection(
        "asset-svc",
        "filename original_name mime_type asset_type size_bytes storage_path"
        " transcode_status uploaded_by uploaded_at deleted_at tags alt_text"
        " content_hash",
        {
            "_id": UUID,
            "filename": TEXT,
            "original_name": TEXT,
            "mime_type": TEXT,
            "asset_type": _one_of("image", "video", "pdf"),
            "size_bytes": WHOLE,
            "optimized_size_bytes": WHOLE_OR_NULL,
            "storage_path": TEXT,
            "optimized_path": TEXT_OR_NULL,
            "sized_paths": ANY_OBJECT,
            "thumbnail_path": TEXT_OR_NULL,
            "transcoded_path": TEXT_OR_NULL,
            "transcode_status": _one_of(
                "pending", "processing", "ready", "failed", "n_a"
            ),
            "transcode_progress": WHOLE_OR_NULL,
            "transcode_codec": TEXT_OR_NULL,
            "error_message": TEXT_OR_NULL,
            "uploaded_by": MOVING,
            "uploaded_at": DATE,
            "deleted_at": DATE_OR_NULL,
            "deleted_by": MOVING_OR_NULL,
            "tags": TEXTS,
            "alt_text": TEXT,
            "content_hash": SHA_256,
            "image_width": WHOLE_OR_NULL,
            "image_height": WHOLE_OR_NULL,
            "focal_x": {**SHARE, "bsonType": ["int", "long", "double", "null"]},
            "focal_y": {**SHARE, "bsonType": ["int", "long", "double", "null"]},
            "purpose": _one_of("general", "product", "tutorial"),
        },
    ),
    "asset_refs": Collection(
        "asset-svc",
        "asset_id tutorial_id block_id",
        {"_id": ID, "asset_id": UUID, "tutorial_id": MOVING, "block_id": TEXT},
    ),
    "platform_settings": Collection(
        "settings-svc",
        "theme video_max_upload_mb open_registration site_name site_description"
        " banners updated_at updated_by",
        {
            "_id": _one_of("platform"),
            "theme": _object(
                "brand_primary brand_secondary brand_accent background surface"
                " text_primary text_secondary hero_bg font_family border_radius"
                " code_theme"
            ),
            "video_max_upload_mb": WHOLE,
            "open_registration": YES_NO,
            "site_name": TEXT,
            "site_description": TEXT,
            "banners": _list_of(ANY_OBJECT),
            "updated_at": DATE,
            "updated_by": MOVING_OR_NULL,
        },
    ),
    "font_pairings": Collection(
        "settings-svc",
        "font_a font_b score",
        {"_id": ID, "font_a": TEXT, "font_b": TEXT, "score": PERCENT},
    ),
    "mqtt_brokers": Collection(
        "mqtt-svc",
        "name type url username password_encrypted qos_default reconnect_delay_ms"
        " active created_by created_at",
        {
            "_id": ID,
            "name": TEXT,
            "type": _one_of("external", "internal"),
            "url": TEXT,
            "username": TEXT_OR_NULL,
            "password_encrypted": TEXT_OR_NULL,
            "qos_default": {**WHOLE, "minimum": 0, "maximum": 2},
            "reconnect_delay_ms": WHOLE,
            "active": YES_NO,
            "created_by": ID,
            "created_at": DATE,
        },
        private=True,
    ),
    "shop_products": Collection(
        "shop-svc",
        "sku category name description tags price stock stock_count badge"
        " bundle_savings tutorial_paths is_active created_at updated_at",
        {
            "_id": ID,
            "sku": TEXT,
            "category": _one_of("mcu", "sensors", "pcbs", "cables", "tools"),
            "name": TEXT,
            "description": TEXT,
            "tags": TEXTS,
            "price": {**NUMBER, "minimum": 0},
            "stock": _one_of("in_stock", "low", "backorder"),
            "stock_count": WHOLE_OR_NULL,
            "badge": _one_of(
                "staff_pick",
                "best_seller",
                "new",
                "bundle_savings",
                "workshop_favourite",
                None,
            ),
            "bundle_savings": WHOLE_OR_NULL,
            "tutorial_paths": TEXTS,
            "image_ids": _list_of(TEXT),
            "is_active": YES_NO,
            "created_at": DATE,
            "updated_at": DATE,
        },
    ),
    "email_logs": Collection(
        "notif-svc",
        "topic to status sent_at error created_at",
        {
            "_id": ID,
            "topic": TEXT,
            "to": TEXT,
            "status": _one_of("pending", "sent", "error"),
            "type": TEXT_OR_NULL,
            "sent_at": DATE_OR_NULL,
            "error": TEXT_OR_NULL,
            "created_at": DATE,
        },
        private=True,
    ),
    "event_outbox": Collection(
        "",
        "topic payload created_at next_attempt_at attempts",
        {
            "_id": ID,
            "topic": TEXT,
            "payload": ANY_OBJECT,
            "created_at": DATE,
            "next_attempt_at": DATE,
            "attempts": WHOLE,
        },
        private=True,
    ),
    "event_dead_letters": Collection(
        "",
        "group_id topic partition offset payload error failed_at",
        {
            "_id": ID,
            "group_id": TEXT,
            "topic": TEXT,
            "partition": WHOLE,
            "offset": WHOLE,
            "payload": ANY_OBJECT,
            "error": TEXT,
            "failed_at": DATE,
        },
        private=True,
    ),
    "handled_events": Collection("", "handled_at", {"_id": TEXT, "handled_at": DATE}),
}


def validation(name: str) -> Shape:
    """The options `create` and `collMod` take for this collection."""
    return {
        "validator": {"$jsonSchema": COLLECTIONS[name].schema},
        "validationLevel": LEVEL,
        "validationAction": ACTION,
    }


async def apply_schemas(db: AsyncDatabase[Any], service: str) -> None:
    """Give the service's collections their schema, where it isn't there yet.

    Several workers start at once, and doing it twice does no harm. A failure
    is logged and doesn't stop the service: while MongoDB only warns, the
    service works as well without.
    """
    mine = [n for n, c in COLLECTIONS.items() if c.owner == service and not c.private]
    try:
        cursor = await db.list_collections(filter={"name": {"$in": mine}})
        present: dict[str, dict[str, Any]] = {}
        async for found in cursor:
            present[found["name"]] = found.get("options") or {}
        for name in mine:
            wanted = validation(name)
            options = present.get(name)
            if options is None:
                try:
                    await db.create_collection(name, **wanted)
                    continue
                except CollectionInvalid:
                    pass  # another worker, or a first write, was faster
                except OperationFailure as exc:
                    if exc.code != NAMESPACE_EXISTS:
                        raise
                options = {}
            if any(options.get(key) != value for key, value in wanted.items()):
                await db.command("collMod", name, **wanted)
                log.info("schema_applied", collection=name)
    except OperationFailure as exc:
        if exc.code == UNAUTHORIZED:
            # Until mongo/init/10-service-users.js has run again on this database
            log.warning("schemas_not_allowed", service=service)
        else:
            log.exception("schemas_failed", service=service)
    except PyMongoError:
        log.exception("schemas_failed", service=service)


async def misfits_count(db: AsyncDatabase[Any], name: str) -> int:
    """How many documents of the collection don't fit its schema."""
    schema = COLLECTIONS[name].schema
    return await db[name].count_documents({"$nor": [{"$jsonSchema": schema}]})


async def misfits(
    db: AsyncDatabase[Any], name: str, limit: int = 20, but_not: Sequence[Any] = ()
) -> list[Shape]:
    """Documents that don't fit, the first `limit`: each `_id`, and the fields
    that are wrong or missing. Never a value."""
    schema = COLLECTIONS[name].schema
    alternatives: list[Shape] = schema.get("anyOf") or [schema]
    required = [f for a in alternatives for f in a["required"]]
    query: Shape = {"$nor": [{"$jsonSchema": schema}]}
    if but_not:
        query["_id"] = {"$nin": list(but_not)}
    found = db[name].find(query).limit(limit)
    result: list[Shape] = []
    async for document in found:
        wrong: list[str] = []
        for key, shape in schema["properties"].items():
            one = {"$jsonSchema": {"properties": {key: shape}}}
            if not await db[name].count_documents({"_id": document["_id"], **one}):
                wrong.append(key)
        missing = [f for f in dict.fromkeys(required) if f not in document]
        result.append({"_id": document["_id"], "wrong": wrong, "missing": missing})
    return result
