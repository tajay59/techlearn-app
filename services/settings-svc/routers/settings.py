import json
from contextlib import suppress
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from redis.exceptions import RedisError

from db.mongodb import get_db
from db.redis import get_redis
from kafka.producer import publish
from models.theme import DEFAULT_THEME, ThemeUpdate
from techlearn_common.audit import PLATFORM, changed_fields, record
from techlearn_common.times import json_default
from utils.auth import get_current_user

router = APIRouter()

THEME_CACHE_KEY = "cache:theme"
THEME_CACHE_TTL = 3600
BANNER_CACHE_KEY = "cache:banners"
BANNER_CACHE_TTL = 300


async def _cached(redis, key: str):
    """The cached answer, or None. Without the cache MongoDB answers."""
    try:
        cached = await redis.get(key)
    except RedisError:
        return None
    return json.loads(cached) if cached else None


async def _cache(redis, key: str, ttl: int, value) -> None:
    with suppress(RedisError):
        await redis.setex(key, ttl, json.dumps(value, default=json_default))


class SettingsUpdate(BaseModel):
    theme: ThemeUpdate | None = None
    # nginx refuses request bodies over 2 GB (nginx/nginx.conf)
    video_max_upload_mb: int | None = Field(None, gt=0, le=2000)
    open_registration: bool | None = None
    site_name: str | None = Field(None, min_length=1, max_length=200)
    site_description: str | None = Field(None, max_length=500)


class BannerSlide(BaseModel):
    id: str
    kind: str = Field(..., pattern="^(tutorial|product)$")
    eyebrow: str | None = None
    tag: str | None = None
    title: str
    desc: str | None = None
    cta: str | None = None
    href: str | None = Field(None, pattern=r"^(https?://|/).*")
    meta: str | None = None
    accentDot: str | None = None
    media_url: str | None = Field(None, pattern=r"^(https?://|/).*")
    media_type: str | None = None
    # Which part of the picture stays in view when the frame crops it
    media_position: str | None = Field(None, pattern="^(top|center|bottom)$")


@router.get("/theme")
async def get_theme(db=Depends(get_db), redis=Depends(get_redis)):
    cached = await _cached(redis, THEME_CACHE_KEY)
    if cached is not None:
        return cached
    doc = await db.platform_settings.find_one({}, {"theme": 1})
    theme = doc["theme"] if doc and "theme" in doc else DEFAULT_THEME
    await _cache(redis, THEME_CACHE_KEY, THEME_CACHE_TTL, theme)
    return theme


@router.get("")
async def get_settings(
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    _, role = current_user
    if role != "admin":
        raise HTTPException(status_code=403)
    doc = await db.platform_settings.find_one({}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Settings not initialised")
    if doc.get("updated_by") is not None:
        doc["updated_by"] = str(doc["updated_by"])
    return doc


@router.get("/banners")
async def get_banners(db=Depends(get_db), redis=Depends(get_redis)):
    cached = await _cached(redis, BANNER_CACHE_KEY)
    if cached is not None:
        return cached
    doc = await db.platform_settings.find_one({}, {"banners": 1})
    if not doc or "banners" not in doc:
        raise HTTPException(status_code=404, detail="Banners not initialised")
    banners = doc["banners"]
    await _cache(redis, BANNER_CACHE_KEY, BANNER_CACHE_TTL, banners)
    return banners


@router.put("/banners")
async def update_banners(
    body: list[BannerSlide],
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
    redis=Depends(get_redis),
):
    _, role = current_user
    if role != "admin":
        raise HTTPException(status_code=403)
    if len(body) != 5:
        raise HTTPException(status_code=422, detail="Exactly 5 banner slides required")
    slides = [s.model_dump() for s in body]
    before = await db.platform_settings.find_one_and_update(
        {}, {"$set": {"banners": slides}}, projection={"banners": 1}
    )
    if before and before.get("banners") != slides:
        await record(db, current_user, "banners.update", PLATFORM)
    await redis.delete(BANNER_CACHE_KEY)
    await publish("settings.banners_updated", {"count": len(slides)})
    return {"updated": True}


@router.put("")
async def update_settings(
    body: SettingsUpdate,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
    redis=Depends(get_redis),
):
    user_id, role = current_user
    if role != "admin":
        raise HTTPException(status_code=403)

    update_data = body.model_dump(exclude_none=True)
    if not update_data:
        raise HTTPException(status_code=422, detail="No fields to update")

    # Merge theme fields rather than overwriting the whole theme sub-document
    theme = update_data.pop("theme", {})
    change: dict = {
        "$set": {f"theme.{k}": v for k, v in theme.items()}
        | update_data
        | {"updated_at": datetime.now(UTC), "updated_by": user_id}
    }
    if "brand_primary" in theme and "brand_primary_dark" not in theme:
        # The dark colour an admin chose belonged to the old light one. Without
        # it the web app derives a dark colour from the new one.
        change["$unset"] = {"theme.brand_primary_dark": ""}
        theme = {**theme, "brand_primary_dark": None}  # for the audit log

    before = await db.platform_settings.find_one_and_update({}, change)
    if before is None:
        theme, update_data = {}, {}  # there is nothing to change yet
        before = {}
    if changed := changed_fields(before.get("theme") or {}, theme):
        await record(db, current_user, "theme.update", PLATFORM, changed_fields=changed)
    if changed := changed_fields(before, update_data):
        await record(
            db, current_user, "settings.update", PLATFORM, changed_fields=changed
        )
    await redis.delete(THEME_CACHE_KEY)
    if "theme" in body.model_dump(exclude_none=True):
        await publish(
            "settings.theme_updated",
            {"theme": body.theme.model_dump(exclude_none=True)},
        )
    return {"updated": True}
