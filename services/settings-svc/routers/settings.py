import json
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from db.mongodb import get_db
from db.redis import get_redis
from kafka.producer import publish
from techlearn_common.audit import PLATFORM, changed_fields, record
from techlearn_common.times import json_default
from utils.auth import get_current_user

_DEFAULT_THEME = {
    "brand_primary": "#133250",
    "brand_secondary": "#34a853",
    "brand_accent": "#fbbc04",
    "background": "#ffffff",
    "surface": "#f8f9fa",
    "text_primary": "#202124",
    "text_secondary": "#5f6368",
    "font_family": "Inter",
    "border_radius": "8px",
    "hero_bg": "#1a1a2e",
    "code_theme": "tomorrow",
}

router = APIRouter()

THEME_CACHE_KEY = "cache:theme"
THEME_CACHE_TTL = 3600
BANNER_CACHE_KEY = "cache:banners"
BANNER_CACHE_TTL = 300


class ThemeUpdate(BaseModel):
    brand_primary: str | None = None
    brand_secondary: str | None = None
    brand_accent: str | None = None
    background: str | None = None
    surface: str | None = None
    text_primary: str | None = None
    text_secondary: str | None = None
    font_family: str | None = None
    border_radius: str | None = None
    hero_bg: str | None = None
    code_theme: str | None = None


class SettingsUpdate(BaseModel):
    theme: ThemeUpdate | None = None
    video_max_upload_mb: int | None = Field(None, gt=0)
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
    cached = await redis.get(THEME_CACHE_KEY)
    if cached:
        return json.loads(cached)
    doc = await db.platform_settings.find_one({}, {"theme": 1})
    theme = doc["theme"] if doc and "theme" in doc else _DEFAULT_THEME
    await redis.setex(
        THEME_CACHE_KEY, THEME_CACHE_TTL, json.dumps(theme, default=json_default)
    )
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
    cached = await redis.get(BANNER_CACHE_KEY)
    if cached:
        return json.loads(cached)
    doc = await db.platform_settings.find_one({}, {"banners": 1})
    if not doc or "banners" not in doc:
        raise HTTPException(status_code=404, detail="Banners not initialised")
    banners = doc["banners"]
    await redis.setex(
        BANNER_CACHE_KEY, BANNER_CACHE_TTL, json.dumps(banners, default=json_default)
    )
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
    update_payload = {f"theme.{k}": v for k, v in theme.items()} | update_data
    update_payload["updated_at"] = datetime.now(UTC)
    update_payload["updated_by"] = user_id

    before = await db.platform_settings.find_one_and_update(
        {}, {"$set": update_payload}
    )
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
