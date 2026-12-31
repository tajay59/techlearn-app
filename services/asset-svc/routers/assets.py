# pyright: strict
import asyncio
import hashlib
import re
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path
from tempfile import SpooledTemporaryFile
from typing import Annotated, Any

import magic
import structlog
from bson import ObjectId
from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    Request,
    UploadFile,
    status,
)
from pydantic import BaseModel, Field, StringConstraints
from pymongo.collation import Collation
from redis.asyncio import Redis

from config import settings
from db.mongodb import get_db
from db.redis import get_redis as _get_redis
from services.asset_service import (
    UnreadablePicture,
    extract_pdf_thumbnail,
    optimise_image,
    resize_image,
    save_file,
)
from services.usage import find_uses, find_uses_of_any
from storage import storage
from techlearn_common.audit import record
from techlearn_common.mongo import Database, Document, either_form
from techlearn_common.paging import DEFAULT_PER_PAGE, MAX_PER_PAGE, Paging
from techlearn_common.problems import Problem
from techlearn_common.times import rfc3339
from utils.auth import get_current_user
from utils.rate_limit import rate_limiter
from utils.sanitise import sanitise_filename
from utils.storage_refs import delete_asset_files
from workers.ffmpeg_worker import worker_status
from workers.transcode_task import transcode_video

_CHUNK = 64 * 1024  # 64 KB read chunk for streaming uploads
_SPOOL_MAX = 10 * 1024 * 1024  # spool ≤10 MB in memory; larger goes to disk

logger = structlog.get_logger()

QUOTA_CACHE_KEY = "assets:quota:used_bytes"
QUOTA_CACHE_TTL = 60  # seconds


# Who may upload (TAD RISK-27). Readers have nothing to upload: everything
# they see comes from tutorials. Admins aren't held to the per-user quota.
UPLOAD_ROLES = {"author", "editor", "admin"}


def _quota_key(user_id: str | None) -> str:
    return f"assets:quota:user:{user_id}" if user_id else QUOTA_CACHE_KEY


async def _get_used_bytes(
    db: Database, redis: Redis, user_id: str | None = None
) -> int:
    """Bytes used by live assets: everyone's, or one uploader's."""
    key = _quota_key(user_id)
    cached = await redis.get(key)
    if cached is not None:
        return int(cached)
    match: Document = {"deleted_at": None}
    if user_id:
        match["uploaded_by"] = either_form(user_id)
    cursor = await db.assets.aggregate(
        [
            {"$match": match},
            {"$group": {"_id": None, "total": {"$sum": "$size_bytes"}}},
        ]
    )
    result = await cursor.to_list(length=1)
    used = result[0]["total"] if result else 0
    await redis.setex(key, QUOTA_CACHE_TTL, str(used))
    return used


async def _max_video_mb(db: Database) -> int:
    """The largest video, in MB, that admins allow (PRD MED-3). Without settings
    in the database, the server's own."""
    site = await db.platform_settings.find_one({}, {"video_max_upload_mb": 1})
    return int((site or {}).get("video_max_upload_mb") or settings.video_max_upload_mb)


async def _forget_usage(redis: Redis, user_id: str) -> None:
    await redis.delete(QUOTA_CACHE_KEY, _quota_key(user_id))


def _queue_conversion(asset_id: str, original: str, uploaded_by: str | None) -> None:
    """Have the Celery worker convert a video; the uploader is told how it
    ends (PRD NTF-6)."""
    # Celery has no types: pyright sees the function, not the task made of it.
    transcode_video.delay(  # pyright: ignore[reportFunctionMemberAccess]
        asset_id, original, uploaded_by
    )


ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}
ALLOWED_VIDEO_TYPES = {
    "video/mp4",
    "video/quicktime",
    "video/x-msvideo",
    "video/x-matroska",
    "video/webm",
}
ALLOWED_PDF_TYPES = {"application/pdf"}
ACCEPTED_TYPES = sorted(ALLOWED_IMAGE_TYPES | ALLOWED_VIDEO_TYPES | ALLOWED_PDF_TYPES)

router = APIRouter()


def _uploader(asset: Document) -> str | None:
    """Who uploaded it, however that is stored (Data Schema 3.2)."""
    return str(asset["uploaded_by"]) if asset.get("uploaded_by") else None


def _is_own(asset: Document, user_id: str) -> bool:
    return _uploader(asset) == user_id


def _shown(asset: Document) -> None:
    """Turn the record into what the API answers. The address is worked out
    each time: one stored at the upload went stale when the CDN changed."""
    asset["id"] = str(asset.pop("_id"))
    asset["public_url"] = _public_url(asset["id"])
    for field in ("uploaded_by", "deleted_by"):
        if asset.get(field) is not None:
            asset[field] = str(asset[field])


def _public_url(asset_id: str) -> str:
    # When CDN is configured, return the full CDN URL so clients fetch directly
    # from the edge without bouncing through the API server.
    if settings.cdn_base_url:
        return f"{settings.cdn_base_url.rstrip('/')}/{asset_id}"
    return f"/media/{asset_id}"


@router.get("/workers/status")
async def get_worker_status(current_user: tuple[str, str] = Depends(get_current_user)):
    _, role = current_user
    if role not in ("admin", "editor"):
        raise HTTPException(status_code=403)
    return await asyncio.to_thread(worker_status)  # it waits for the worker's answer


# ── Step 22: storage usage ────────────────────────────────────────────────────


@router.get("/usage")
async def get_usage(
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    _, role = current_user
    if role != "admin":
        raise HTTPException(status_code=403)
    redis = _get_redis()
    used_bytes = await _get_used_bytes(db, redis)
    return {
        "used_bytes": used_bytes,
        "quota_bytes": int(settings.storage_quota_gb * 1024**3),
        "quota_gb": settings.storage_quota_gb,
    }


# ── Step 21: trash — declared before /{asset_id} ─────────────────────────────


@router.get("/trash")
async def list_trash(
    paging: Paging = Depends(),
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    _, role = current_user
    if role != "admin":
        raise HTTPException(status_code=403)
    items, total = await paging.find(
        db.assets, {"deleted_at": {"$ne": None}}, [("deleted_at", -1), ("_id", -1)]
    )
    for a in items:
        _shown(a)
    return paging.answer(items, total)


MAX_WORDS = 10  # of a search; the rest are ignored


def _has(word: str) -> Document:
    """The word, or a part of one, in a file's name, description or tags."""
    found = {"$regex": re.escape(word), "$options": "i"}
    return {"$or": [{f: found} for f in ("original_name", "alt_text", "tags")]}


_SORT_MAP = {
    "newest": ("uploaded_at", -1),
    "oldest": ("uploaded_at", 1),
    "largest": ("size_bytes", -1),
    "smallest": ("size_bytes", 1),
    "name": ("original_name", 1),
}


@router.get("/tags")
async def list_tags(
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    _, role = current_user
    if role not in ("admin", "editor"):
        raise HTTPException(status_code=403)
    result = await db.assets.distinct(
        "tags", {"deleted_at": None, "tags": {"$exists": True, "$ne": []}}
    )
    tags = sorted(t for t in result if isinstance(t, str) and t)
    return {"tags": tags}


@router.get("")
async def list_assets(
    cursor: str | None = Query(None),
    per_page: int = Query(DEFAULT_PER_PAGE, ge=1, le=MAX_PER_PAGE),
    type: str | None = Query(None),
    q: str | None = Query(None),
    sort: str | None = Query(None),
    tag: str | None = Query(None),
    purpose: str | None = Query(None),
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
    _rl: None = Depends(rate_limiter(max_calls=120, window_seconds=60)),
):
    user_id, role = current_user

    sort_key, sort_dir = _SORT_MAP.get(sort or "newest", ("uploaded_at", -1))
    use_cursor = sort_key == "uploaded_at"

    base_query: Document = (
        {"deleted_at": None}
        if role in ("admin", "editor")
        else {"uploaded_by": either_form(user_id), "deleted_at": None}
    )
    if type and type in ("image", "video", "pdf"):
        base_query["asset_type"] = type
    if q and q.strip():
        base_query["$and"] = [_has(word) for word in q[:200].split()[:MAX_WORDS]]
    if tag and tag.strip():
        base_query["tags"] = tag.strip()
    if purpose and purpose.strip():
        base_query["purpose"] = purpose.strip()

    page_query = dict(base_query)
    skip = 0
    if use_cursor and cursor:
        try:
            cursor_dt = datetime.fromisoformat(cursor.replace("Z", "+00:00"))
            op = "$lt" if sort_dir == -1 else "$gt"
            page_query["uploaded_at"] = {op: cursor_dt}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid cursor") from exc
    elif not use_cursor and cursor:
        try:
            skip = int(cursor)
            if not 0 <= skip < 2**31:  # MongoDB takes no other $skip
                raise ValueError(cursor)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid cursor") from exc

    order = {sort_key: sort_dir}
    if not use_cursor:
        # Files alike in size or name need an order too, or a page can repeat
        # one and leave out another.
        order["_id"] = 1
    items_pipeline: list[Document] = [{"$match": page_query}, {"$sort": order}]
    if skip:
        items_pipeline.append({"$skip": skip})
    items_pipeline += [
        {"$limit": per_page + 1},
        {
            "$lookup": {
                "from": "asset_refs",
                "localField": "_id",
                "foreignField": "asset_id",
                "as": "_refs",
            }
        },
        {"$addFields": {"ref_count": {"$size": "$_refs"}}},
        {"$unset": "_refs"},
    ]

    # Two queries rather than one $facet: the total is of every page, not of
    # those from here on. Names in the order of the alphabet, not capitals first.
    collation = Collation("en") if sort_key == "original_name" else None
    items = await (
        await db.assets.aggregate(items_pipeline, collation=collation)
    ).to_list()
    total = await db.assets.count_documents(base_query)

    has_more = len(items) > per_page
    if has_more:
        items = items[:per_page]

    next_cursor = None
    if has_more and items:
        if use_cursor:
            last_dt = items[-1].get("uploaded_at")
            if isinstance(last_dt, datetime):
                next_cursor = rfc3339(last_dt)
        else:
            next_cursor = str(skip + per_page)

    for a in items:
        _shown(a)

    # By cursor, so without page numbers: files arrive while someone scrolls.
    return {"data": items, "meta": {"total": total, "next_cursor": next_cursor}}


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def upload_asset(
    request: Request,
    file: UploadFile = File(...),
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
    _rl: None = Depends(rate_limiter(max_calls=20, window_seconds=60)),
):
    user_id, role = current_user
    if role not in UPLOAD_ROLES:
        # Refused before anything is stored or counted against a quota (TAD RISK-27).
        raise HTTPException(
            status_code=403, detail="Only authors, editors and admins can upload files"
        )
    asset_id = str(uuid.uuid4())
    safe_name = sanitise_filename(file.filename)

    # Stream upload: read in chunks to avoid loading the full file into memory.
    spool = SpooledTemporaryFile(max_size=_SPOOL_MAX)
    hasher = hashlib.sha256()
    header_buf = b""
    size_bytes = 0
    while True:
        chunk = await file.read(_CHUNK)
        if not chunk:
            break
        spool.write(chunk)
        hasher.update(chunk)
        size_bytes += len(chunk)
        if len(header_buf) < 2048:
            header_buf += chunk
    spool.seek(0)

    mime = magic.from_buffer(header_buf[:2048], mime=True)
    if mime not in (ALLOWED_IMAGE_TYPES | ALLOWED_VIDEO_TYPES | ALLOWED_PDF_TYPES):
        spool.close()
        raise Problem(
            "unsupported-media-type", "Unsupported file type", accepted=ACCEPTED_TYPES
        )

    if mime in ALLOWED_VIDEO_TYPES:
        max_mb = await _max_video_mb(db)
    elif mime in ALLOWED_IMAGE_TYPES:
        max_mb = settings.image_max_upload_mb
    else:
        max_mb = settings.pdf_max_upload_mb
    if size_bytes > max_mb * 1024 * 1024:
        spool.close()
        raise Problem(
            "payload-too-large",
            f"File exceeds {max_mb}MB limit",
            max_bytes=max_mb * 1024 * 1024,
        )

    # ── Step 22: quota check ─────────────────────────────────────────────────
    redis = _get_redis()
    quota_bytes = int(settings.storage_quota_gb * 1024**3)
    used_bytes = await _get_used_bytes(db, redis)
    if used_bytes + size_bytes > quota_bytes:
        spool.close()
        raise HTTPException(status_code=507, detail="Storage quota exceeded")
    if role != "admin" and settings.storage_quota_per_user_gb > 0:
        user_quota = int(settings.storage_quota_per_user_gb * 1024**3)
        if await _get_used_bytes(db, redis, user_id) + size_bytes > user_quota:
            spool.close()
            raise HTTPException(
                status_code=507,
                detail=f"Your storage quota ({settings.storage_quota_per_user_gb:g} GB) is full; delete files you no longer use",
            )

    # ── Step 23: content-hash deduplication ──────────────────────────────────
    content_hash = hasher.hexdigest()
    existing = await db.assets.find_one(
        {"content_hash": content_hash, "deleted_at": None}
    )
    if existing:
        spool.close()  # don't need the uploaded bytes — file already stored
        new_id = str(uuid.uuid4())
        public_url = _public_url(new_id)
        transcode_status = existing.get("transcode_status", "n_a")
        # The first upload's job updates only its own record, and a failed one
        # is over, so a video that isn't converted yet gets a job of its own.
        convert = existing["asset_type"] == "video" and transcode_status != "ready"
        if convert:
            transcode_status = "pending"
        dedup_doc: Document = {
            "_id": new_id,
            "filename": f"{new_id}{Path(safe_name).suffix}",
            "original_name": safe_name,
            "mime_type": existing["mime_type"],
            "asset_type": existing["asset_type"],
            "size_bytes": existing["size_bytes"],
            "optimized_size_bytes": existing.get("optimized_size_bytes"),
            "storage_path": existing["storage_path"],
            "thumbnail_path": existing.get("thumbnail_path"),
            "optimized_path": existing.get("optimized_path"),
            "transcoded_path": existing.get("transcoded_path"),
            "transcode_status": transcode_status,
            "transcode_progress": None
            if convert
            else existing.get("transcode_progress"),
            "transcode_codec": None if convert else existing.get("transcode_codec"),
            "error_message": None,
            "uploaded_by": user_id,
            "uploaded_at": datetime.now(UTC),
            "deleted_at": None,
            "deleted_by": None,
            "tags": [],
            "alt_text": "",
            "content_hash": content_hash,
            "image_width": existing.get("image_width"),
            "image_height": existing.get("image_height"),
        }
        # Shares the first upload's files; deleting either asset keeps files the
        # other still holds (utils/storage_refs.py, DATA-1).
        await db.assets.insert_one(dedup_doc)
        await _forget_usage(redis, user_id)  # a copy counts too (DATA-21)
        if convert:
            _queue_conversion(new_id, existing["storage_path"], user_id)
        return {
            "asset_id": new_id,
            "public_url": public_url,
            "status": transcode_status,
            "deduplicated": True,
        }

    image_width: int | None = None
    image_height: int | None = None

    if mime in ALLOWED_IMAGE_TYPES:
        asset_type = "image"
        spool.seek(0)
        storage_path = await save_file(spool, asset_id, safe_name, "images/originals")
        spool.close()
        _executor = request.app.state.image_executor
        try:
            (
                optimized_path,
                thumbnail_path,
                optimized_size_bytes,
                image_width,
                image_height,
            ) = await asyncio.get_event_loop().run_in_executor(
                _executor, optimise_image, storage_path, asset_id
            )
        except Exception as exc:
            # No record will point at the original, so it goes too.
            await asyncio.to_thread(storage.delete, storage_path)
            if isinstance(exc, UnreadablePicture):
                raise HTTPException(
                    status_code=415,
                    detail="This picture can't be read; it may be damaged or too large",
                ) from exc
            raise
        transcode_status = "n_a"
    elif mime in ALLOWED_VIDEO_TYPES:
        asset_type = "video"
        spool.seek(0)
        storage_path = await save_file(spool, asset_id, safe_name, "videos/originals")
        spool.close()
        optimized_path = None
        optimized_size_bytes = None
        thumbnail_path = None
        transcode_status = "pending"
    elif mime in ALLOWED_PDF_TYPES:
        asset_type = "pdf"
        spool.seek(0)
        storage_path = await save_file(spool, asset_id, safe_name, "pdfs/originals")
        spool.close()
        optimized_path = None
        optimized_size_bytes = None
        thumbnail_path = await asyncio.get_event_loop().run_in_executor(
            request.app.state.image_executor,
            extract_pdf_thumbnail,
            storage_path,
            asset_id,
        )
        transcode_status = "n_a"
    else:
        spool.close()
        raise Problem(
            "unsupported-media-type", "Unsupported file type", accepted=ACCEPTED_TYPES
        )

    public_url = _public_url(asset_id)

    doc: Document = {
        "_id": asset_id,
        "filename": f"{asset_id}{Path(safe_name).suffix}",
        "original_name": safe_name,
        "mime_type": mime,
        "asset_type": asset_type,
        "size_bytes": size_bytes,
        "optimized_size_bytes": optimized_size_bytes,
        "storage_path": storage_path,
        "thumbnail_path": thumbnail_path,
        "optimized_path": optimized_path,
        "transcoded_path": None,
        "transcode_status": transcode_status,
        "transcode_progress": None,
        "transcode_codec": None,
        "error_message": None,
        "uploaded_by": user_id,
        "uploaded_at": datetime.now(UTC),
        "deleted_at": None,
        "deleted_by": None,
        "tags": [],
        "alt_text": "",
        "content_hash": content_hash,
        "image_width": image_width,
        "image_height": image_height,
    }
    await db.assets.insert_one(doc)
    await _forget_usage(redis, user_id)  # Invalidate quota caches after new upload

    if asset_type == "video":
        _queue_conversion(asset_id, storage_path, user_id)

    return {"asset_id": asset_id, "public_url": public_url, "status": transcode_status}


# ---------------------------------------------------------------------------
# File serve — declared BEFORE /{asset_id} so FastAPI matches it first
# ---------------------------------------------------------------------------

# Narrower copies of a picture, for phones (srcset). Made from the optimised
# picture the first time one is asked for, then stored. Only these names are
# accepted, so a request can't make the service resize to any width.
IMAGE_WIDTHS = {"w640": 640, "w960": 960, "w1920": 1920}


async def _sized_image(
    asset: Document, variant: str, request: Request, db: Database
) -> str | None:
    sized_paths: Document = asset.get("sized_paths") or {}
    stored = sized_paths.get(variant)
    if stored and storage.exists(stored):
        return stored
    source = asset.get("optimized_path") or asset.get("storage_path")
    if not source or not storage.exists(source):
        return None
    try:
        ref = await asyncio.get_event_loop().run_in_executor(
            request.app.state.image_executor,
            resize_image,
            source,
            asset["_id"],
            variant,
            IMAGE_WIDTHS[variant],
        )
    except Exception as exc:
        logger.warning(
            "image_resize_failed",
            asset_id=asset["_id"],
            variant=variant,
            error=str(exc),
        )
        return None
    await db.assets.update_one(
        {"_id": asset["_id"]}, {"$set": {f"sized_paths.{variant}": ref}}
    )
    return ref


async def _serve(
    asset_id: str, variant: str, request: Request, db: Database, public: bool = False
):
    """A stored file. `public` is `/media/`, which asks for no sign-in: it gives
    a picture or a video only as a copy made for pages, never the file as
    uploaded."""
    asset = await db.assets.find_one({"_id": asset_id})
    if not asset:
        raise HTTPException(status_code=404)

    asset_type = asset.get("asset_type")
    etag = f'"{asset_id}"' if variant not in IMAGE_WIDTHS else f'"{asset_id}-{variant}"'

    # A video's own people can fetch it as uploaded until it is converted. The same
    # address gives the converted copy after that, so nothing may keep the first.
    settled = (
        asset_type != "video"
        or variant == "thumbnail"
        or bool(asset.get("transcoded_path"))
    )

    if settled and request.headers.get("if-none-match") == etag:
        from fastapi.responses import Response

        return Response(status_code=304, headers={"ETag": etag})

    # `private`: what asks for a sign-in is for that person's browser only.
    headers = (
        {
            "Cache-Control": f"{'public' if public else 'private'}, max-age=31536000, immutable",
            "ETag": etag,
        }
        if settled
        else {"Cache-Control": "no-store"}
    )

    if asset_type == "image":
        if variant == "original" and not public:
            path = asset.get("storage_path")
            media_type = asset.get("mime_type", "image/jpeg")
        elif variant in IMAGE_WIDTHS and (
            sized := await _sized_image(asset, variant, request, db)
        ):
            path = sized
            media_type = "image/webp"
        elif public:
            path = asset.get("optimized_path") or await _sized_image(
                asset, "w1920", request, db
            )
            media_type = "image/webp"
        else:
            path = asset.get("optimized_path") or asset.get("storage_path")
            media_type = (
                "image/webp"
                if asset.get("optimized_path")
                else asset.get("mime_type", "image/jpeg")
            )
    elif asset_type == "video":
        if variant == "thumbnail":
            path = asset.get("thumbnail_path")
            if not path or not storage.exists(path):
                raise HTTPException(
                    status_code=404, detail="Thumbnail not yet available"
                )
            media_type = "image/jpeg"
        elif public and not asset.get("transcoded_path"):
            # As for pictures: never the file as uploaded, which can say where
            # it was filmed, and which many browsers can't play.
            raise HTTPException(status_code=404, detail="The video isn't converted yet")
        else:
            path = asset.get("transcoded_path") or asset.get("storage_path")
            media_type = (
                "video/mp4"
                if asset.get("transcoded_path")
                else asset.get("mime_type", "video/mp4")
            )
    elif asset_type == "pdf":
        if variant == "thumbnail":
            path = asset.get("thumbnail_path")
            media_type = "image/webp"
        else:
            path = asset.get("storage_path")
            media_type = "application/pdf"
    else:
        raise HTTPException(status_code=415, detail="Unknown asset type")

    if not path or not storage.exists(path):
        raise HTTPException(status_code=404, detail="File not found")

    return storage.serve_response(path, media_type=media_type, headers=headers)


@router.get("/{asset_id}/serve")
async def serve_asset(
    asset_id: str,
    request: Request,
    variant: str = "optimized",
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_id, role = current_user
    asset = await db.assets.find_one({"_id": asset_id, "deleted_at": None})
    if not asset:
        raise HTTPException(status_code=404)
    if role not in ("admin", "editor") and not _is_own(asset, user_id):
        raise HTTPException(status_code=403)
    return await _serve(asset_id, variant, request, db)


# ── Step 15: retry-transcode must be declared before /{asset_id} ────────────


@router.post("/{asset_id}/retry-transcode", status_code=status.HTTP_202_ACCEPTED)
async def retry_transcode(
    asset_id: str,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_id, role = current_user
    asset = await db.assets.find_one({"_id": asset_id})
    if not asset:
        raise HTTPException(status_code=404)
    if role not in ("admin", "editor") and asset.get("uploaded_by") != user_id:
        raise HTTPException(status_code=403)
    if asset.get("asset_type") != "video":
        raise HTTPException(status_code=400, detail="Asset is not a video")
    if asset.get("transcode_status") != "failed":
        raise HTTPException(
            status_code=400, detail="Only failed transcodes can be retried"
        )
    await db.assets.update_one(
        {"_id": asset_id},
        {
            "$set": {
                "transcode_status": "pending",
                "transcode_progress": None,
                "error_message": None,
            }
        },
    )
    _queue_conversion(asset_id, asset["storage_path"], _uploader(asset))
    return {"ok": True}


# ── Step 16: lightweight status poll endpoint ────────────────────────────────


@router.post("/{asset_id}/events/token", status_code=200)
async def get_events_token(
    asset_id: str,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    """Issue a short-lived token (30 s) for use with the SSE endpoint.
    Browser EventSource cannot set Authorization headers, so auth is done
    via a one-time query-param token stored in Redis."""
    user_id, role = current_user
    asset = await db.assets.find_one({"_id": asset_id}, {"uploaded_by": 1})
    if not asset:
        raise HTTPException(status_code=404)
    if role not in ("admin", "editor") and not _is_own(asset, user_id):
        raise HTTPException(status_code=403)
    token = str(uuid.uuid4())
    redis = _get_redis()
    await redis.setex(f"sse_token:{token}", 30, f"{user_id}:{role}:{asset_id}")
    return {"token": token}


@router.get("/{asset_id}/events")
async def stream_asset_events(
    asset_id: str,
    token: str = Query(...),
    db: Database = Depends(get_db),
):
    """SSE stream of transcode progress events for one asset.
    Authenticate via a short-lived token from POST /{asset_id}/events/token."""
    from fastapi.responses import StreamingResponse

    redis = _get_redis()
    token_data = await redis.get(f"sse_token:{token}")
    if not token_data:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    await redis.delete(f"sse_token:{token}")  # one-time use

    # Text, not bytes: the client decodes what it reads (db/redis.py).
    _user_id, _role, stored_asset_id = token_data.split(
        ":",  # pyright: ignore[reportArgumentType]
        2,
    )
    if stored_asset_id != asset_id:
        raise HTTPException(status_code=403)

    # Check if asset is already in a terminal state — send one event and close.
    asset = await db.assets.find_one(
        {"_id": asset_id},
        {"transcode_status": 1, "transcode_progress": 1, "error_message": 1},
    )
    if not asset:
        raise HTTPException(status_code=404)

    async def _event_stream():
        import json

        status = asset.get("transcode_status")
        if status in ("ready", "failed", "n_a"):
            payload = {"status": status, "progress": asset.get("transcode_progress")}
            yield f"data: {json.dumps(payload)}\n\n"
            return

        # Subscribe to Redis pub/sub for live progress
        # redis-py gives these methods' parameters and messages no types.
        pubsub = redis.pubsub()  # pyright: ignore[reportUnknownMemberType]
        await pubsub.subscribe(f"asset:{asset_id}:progress")
        try:
            messages: AsyncIterator[dict[str, Any]]
            messages = pubsub.listen()  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
            async for message in messages:
                if message["type"] != "message":
                    continue
                yield f"data: {message['data']}\n\n"
                parsed = json.loads(message["data"])
                if parsed.get("status") in ("ready", "failed"):
                    break
        finally:
            await pubsub.unsubscribe(  # pyright: ignore[reportUnknownMemberType]
                f"asset:{asset_id}:progress"
            )
            await pubsub.aclose()

    return StreamingResponse(
        _event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/{asset_id}/status")
async def get_asset_status(
    asset_id: str,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    asset = await db.assets.find_one(
        {"_id": asset_id},
        {
            "transcode_status": 1,
            "transcode_progress": 1,
            "transcode_codec": 1,
            "error_message": 1,
        },
    )
    if not asset:
        raise HTTPException(status_code=404)
    return {
        "id": asset_id,
        "transcode_status": asset.get("transcode_status"),
        "transcode_progress": asset.get("transcode_progress"),
        "transcode_codec": asset.get("transcode_codec"),
        "error_message": asset.get("error_message"),
    }


# ── Step 20: asset reference tracking ────────────────────────────────────────


async def _tutorials(db: Database, ids: set[str]) -> dict[str, Document]:
    """These tutorials by ID, without those that are gone. `asset_refs` keeps
    a tutorial's ID as text (DATA-3)."""
    object_ids = [ObjectId(i) for i in ids if ObjectId.is_valid(i)]
    cursor = db.tutorials.find(
        {"_id": {"$in": object_ids}},
        {"title": 1, "slug": 1, "status": 1, "author_id": 1},
    )
    return {str(t["_id"]): t async for t in cursor}


class AssetRefBody(BaseModel):
    tutorial_id: str = Field(max_length=64)
    block_id: str = Field(max_length=64)
    field: str = Field("", max_length=64)


@router.post("/{asset_id}/ref", status_code=200)
async def upsert_asset_ref(
    asset_id: str,
    body: AssetRefBody,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    """Recorded only by someone who may edit the tutorial, and only between a
    file and a tutorial that exist."""
    user_id, role = current_user
    tutorial = (await _tutorials(db, {body.tutorial_id})).get(body.tutorial_id)
    if not tutorial or not await db.assets.find_one({"_id": asset_id}, {"_id": 1}):
        raise HTTPException(status_code=404)
    if role not in ("editor", "admin") and str(tutorial.get("author_id")) != user_id:
        raise HTTPException(status_code=403)

    await db.asset_refs.update_one(
        {
            "asset_id": asset_id,
            "tutorial_id": body.tutorial_id,
            "block_id": body.block_id,
        },
        {"$set": {"field": body.field}},
        upsert=True,
    )
    return {"ok": True}


@router.get("/{asset_id}/refs", status_code=200)
async def list_asset_refs(
    asset_id: str,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    """Return all tutorials that reference this asset, deduplicated by tutorial."""
    _, role = current_user
    if role not in ("admin", "editor"):
        raise HTTPException(status_code=403)

    refs = await db.asset_refs.find({"asset_id": asset_id}).to_list(length=200)
    tut_map = await _tutorials(db, {r["tutorial_id"] for r in refs})

    seen: set[str] = set()
    result: list[Document] = []
    for ref in refs:
        tid = ref["tutorial_id"]
        if tid in seen:
            continue
        seen.add(tid)
        tut = tut_map.get(tid, {})
        result.append(
            {
                "tutorial_id": tid,
                "title": tut.get("title") or "Untitled",
                "slug": tut.get("slug") or "",
                "status": tut.get("status") or "draft",
                "block_id": ref.get("block_id", ""),
                "field": ref.get("field", ""),
            }
        )

    return {"refs": result}


# ── Step 21: restore from trash ──────────────────────────────────────────────


@router.post("/{asset_id}/restore", status_code=200)
async def restore_asset(
    asset_id: str,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    _, role = current_user
    if role != "admin":
        raise HTTPException(status_code=403)
    asset = await db.assets.find_one({"_id": asset_id})
    if not asset:
        raise HTTPException(status_code=404)
    if asset.get("deleted_at") is None:
        raise HTTPException(status_code=400, detail="Asset is not in trash")
    await db.assets.update_one(
        {"_id": asset_id},
        {"$set": {"deleted_at": None, "deleted_by": None}},
    )
    return {"ok": True}


# ── Step 21: permanent delete (admin, trash only) ────────────────────────────


@router.delete("/{asset_id}/permanent", status_code=204)
async def purge_asset(
    asset_id: str,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    _, role = current_user
    if role != "admin":
        raise HTTPException(status_code=403)
    asset = await db.assets.find_one({"_id": asset_id})
    if not asset:
        raise HTTPException(status_code=404)
    if asset.get("deleted_at") is None:
        raise HTTPException(
            status_code=400, detail="Asset must be trashed before permanent deletion"
        )
    # Document first, then the files no other asset holds (DATA-1).
    result = await db.assets.delete_one({"_id": asset_id})
    if result.deleted_count:  # and not by a second request a moment ago
        await record(db, current_user, "asset.purge", asset_id)
    await db.asset_refs.delete_many({"asset_id": asset_id})
    await delete_asset_files(db, asset)


# ── Step 14: alt-text PATCH ──────────────────────────────────────────────────

VALID_PURPOSES = {"general", "product", "tutorial"}


class AssetPatch(BaseModel):
    alt_text: str | None = Field(default=None, max_length=500)
    original_name: str | None = Field(default=None, max_length=255)
    focal_x: float | None = Field(default=None, ge=0.0, le=1.0)
    focal_y: float | None = Field(default=None, ge=0.0, le=1.0)
    purpose: str | None = Field(default=None, max_length=32)


@router.patch("/{asset_id}", status_code=200)
async def patch_asset(
    asset_id: str,
    body: AssetPatch,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_id, role = current_user
    asset = await db.assets.find_one({"_id": asset_id})
    if not asset:
        raise HTTPException(status_code=404)
    if role not in ("admin", "editor") and not _is_own(asset, user_id):
        raise HTTPException(status_code=403)
    update: Document = {}
    if body.alt_text is not None:
        update["alt_text"] = body.alt_text
    if body.original_name is not None:
        update["original_name"] = body.original_name.strip() or asset.get(
            "original_name", ""
        )
    if body.focal_x is not None:
        update["focal_x"] = body.focal_x
    if body.focal_y is not None:
        update["focal_y"] = body.focal_y
    if body.purpose is not None:
        if body.purpose not in VALID_PURPOSES:
            raise HTTPException(
                status_code=422,
                detail=f"purpose must be one of {sorted(VALID_PURPOSES)}",
            )
        update["purpose"] = body.purpose
    if update:
        await db.assets.update_one({"_id": asset_id}, {"$set": update})
    return {"ok": True}


# ── Tags ─────────────────────────────────────────────────────────────────────


class TagBody(BaseModel):
    tag: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)
    ]


@router.post("/{asset_id}/tags", status_code=200)
async def add_tag(
    asset_id: str,
    body: TagBody,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_id, role = current_user
    asset = await db.assets.find_one({"_id": asset_id, "deleted_at": None})
    if not asset:
        raise HTTPException(status_code=404)
    if role not in ("admin", "editor") and not _is_own(asset, user_id):
        raise HTTPException(status_code=403)
    await db.assets.update_one(
        {"_id": asset_id}, {"$addToSet": {"tags": body.tag.lower()}}
    )
    return {"ok": True}


@router.delete("/{asset_id}/tags/{tag}", status_code=200)
async def remove_tag(
    asset_id: str,
    tag: str,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_id, role = current_user
    asset = await db.assets.find_one({"_id": asset_id, "deleted_at": None})
    if not asset:
        raise HTTPException(status_code=404)
    if role not in ("admin", "editor") and not _is_own(asset, user_id):
        raise HTTPException(status_code=403)
    await db.assets.update_one(
        {"_id": asset_id}, {"$pull": {"tags": tag.strip().lower()}}
    )
    return {"ok": True}


@router.get("/{asset_id}")
async def get_asset(
    asset_id: str,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_id, role = current_user
    asset = await db.assets.find_one({"_id": asset_id, "deleted_at": None})
    if not asset:
        raise HTTPException(status_code=404)
    if role not in ("admin", "editor") and not _is_own(asset, user_id):
        raise HTTPException(status_code=403)
    _shown(asset)
    asset["ref_count"] = await db.asset_refs.count_documents({"asset_id": asset["id"]})
    return asset


# ── Step 21: soft-delete with in-use check (Step 20) ─────────────────────────


@router.delete("/{asset_id}", status_code=204)
async def delete_asset(
    asset_id: str,
    force: bool = Query(False),
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
    _rl: None = Depends(rate_limiter(max_calls=60, window_seconds=60, name="asset")),
):
    user_id, role = current_user
    any_file = role in ("admin", "editor")
    if not any_file and role != "author":
        raise HTTPException(status_code=403)
    asset = await db.assets.find_one({"_id": asset_id, "deleted_at": None})
    if not asset:
        raise HTTPException(status_code=404)
    if not any_file and not _is_own(asset, user_id):
        raise HTTPException(status_code=403)

    # A file in the trash is gone from every page at once, so an author, who may
    # not see all the pages that use it, can't force this.
    if not (force and any_file):
        used_by, places = await find_uses(db, asset_id)
        in_use = bool(used_by or places)
        if any_file:  # they are also warned of a use that isn't saved yet
            refs = await db.asset_refs.find({"asset_id": asset_id}).to_list(length=50)
            used_by |= {r["tutorial_id"] for r in refs}
            in_use = in_use or bool(refs)
        if in_use:
            tutorials = await _tutorials(db, used_by)
            if not any_file:  # the title of someone else's draft isn't theirs to see
                hidden = [
                    tutorial_id
                    for tutorial_id, t in tutorials.items()
                    if t.get("status") != "published"
                    and str(t.get("author_id")) != user_id
                ]
                if hidden:
                    places.append("another author's tutorial")
                for tutorial_id in hidden:
                    del tutorials[tutorial_id]
            raise Problem(
                "file-in-use",
                "This file is in use, so it wasn't moved to the trash.",
                tutorials=[
                    {"id": tutorial_id, "title": t.get("title", "Untitled")}
                    for tutorial_id, t in tutorials.items()
                ],
                places=places,
            )

    await db.assets.update_one(
        {"_id": asset_id},
        {"$set": {"deleted_at": datetime.now(UTC), "deleted_by": user_id}},
    )
    # The room it took is free at once.
    await _forget_usage(_get_redis(), _uploader(asset) or "")


# ── Bulk soft-delete ──────────────────────────────────────────────────────────


class BulkDeleteBody(BaseModel):
    ids: list[str] = Field(..., min_length=1, max_length=200)
    # Also the files that are in use, once the caller has seen where
    force: bool = False


@router.post("/bulk-delete", status_code=200)
async def bulk_delete_assets(
    body: BulkDeleteBody,
    current_user: tuple[str, str] = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_id, role = current_user
    if role not in ("admin", "editor"):
        raise HTTPException(status_code=403)
    if not body.force:
        # Those in the trash already don't count: nothing changes for them.
        ids: list[str] = await db.assets.distinct(
            "_id", {"_id": {"$in": body.ids}, "deleted_at": None}
        )
        used_by, places, used = await find_uses_of_any(db, ids)
        # As for one file, also a use that isn't saved yet.
        refs = await db.asset_refs.find({"asset_id": {"$in": ids}}).to_list(length=1000)
        used_by |= {r["tutorial_id"] for r in refs}
        used |= {r["asset_id"] for r in refs}
        if used:
            tutorials = await _tutorials(db, used_by)
            raise Problem(
                "file-in-use",
                f"{len(used)} of these files are in use, so nothing was moved to the trash."
                if len(used) > 1
                else "One of these files is in use, so nothing was moved to the trash.",
                asset_ids=sorted(used),
                tutorials=[
                    {"id": tutorial_id, "title": t.get("title", "Untitled")}
                    for tutorial_id, t in tutorials.items()
                ],
                places=places,
            )
    now = datetime.now(UTC)
    result = await db.assets.update_many(
        {"_id": {"$in": body.ids}, "deleted_at": None},
        {"$set": {"deleted_at": now, "deleted_by": user_id}},
    )
    return {"deleted": result.modified_count}
