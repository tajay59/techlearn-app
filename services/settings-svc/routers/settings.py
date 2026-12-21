import json
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from db.mongodb import get_db
from db.redis import get_redis
from kafka.producer import publish
from utils.auth import get_current_user

_DEFAULT_THEME = {
    "brand_primary":   "#133250",
    "brand_secondary": "#34a853",
    "brand_accent":    "#fbbc04",
    "background":      "#ffffff",
    "surface":         "#f8f9fa",
    "text_primary":    "#202124",
    "text_secondary":  "#5f6368",
    "font_family":     "Inter",
    "border_radius":   "8px",
    "hero_bg":         "#1a1a2e",
    "code_theme":      "tomorrow",
}

router = APIRouter()

THEME_CACHE_KEY   = "cache:theme"
THEME_CACHE_TTL   = 3600
BANNER_CACHE_KEY  = "cache:banners"
BANNER_CACHE_TTL  = 300


class ThemeUpdate(BaseModel):
    brand_primary:   Optional[str] = None
    brand_secondary: Optional[str] = None
    brand_accent:    Optional[str] = None
    background:      Optional[str] = None
    surface:         Optional[str] = None
    text_primary:    Optional[str] = None
    text_secondary:  Optional[str] = None
    font_family:     Optional[str] = None
    border_radius:   Optional[str] = None
    hero_bg:         Optional[str] = None
    code_theme:      Optional[str] = None


class SettingsUpdate(BaseModel):
    theme:                Optional[ThemeUpdate] = None
    video_max_upload_mb:  Optional[int] = Field(None, gt=0)
    open_registration:    Optional[bool] = None
    site_name:            Optional[str] = Field(None, min_length=1, max_length=200)
    site_description:     Optional[str] = Field(None, max_length=500)


class BannerSlide(BaseModel):
    id:          str
    kind:        str = Field(..., pattern="^(tutorial|product)$")
    eyebrow:     Optional[str] = None
    tag:         Optional[str] = None
    title:       str
    desc:        Optional[str] = None
    cta:         Optional[str] = None
    href:        Optional[str] = Field(None, pattern=r"^(https?://|/).*")
    meta:        Optional[str] = None
    accentDot:   Optional[str] = None
    media_url:   Optional[str] = Field(None, pattern=r"^(https?://|/).*")
    media_type:  Optional[str] = None
    # Which part of the picture stays in view when the frame crops it
    media_position: Optional[str] = Field(None, pattern="^(top|center|bottom)$")


@router.get("/theme")
async def get_theme(db=Depends(get_db), redis=Depends(get_redis)):
    cached = await redis.get(THEME_CACHE_KEY)
    if cached:
        return json.loads(cached)
    doc = await db.platform_settings.find_one({}, {"theme": 1})
    theme = doc["theme"] if doc and "theme" in doc else _DEFAULT_THEME
    await redis.setex(THEME_CACHE_KEY, THEME_CACHE_TTL, json.dumps(theme, default=str))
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
    await redis.setex(BANNER_CACHE_KEY, BANNER_CACHE_TTL, json.dumps(banners, default=str))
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
    await db.platform_settings.update_one({}, {"$set": {"banners": slides}})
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

    if "theme" in update_data:
        # Merge theme fields rather than overwriting the whole theme sub-document
        update_payload = {f"theme.{k}": v for k, v in update_data.pop("theme").items()}
        update_payload.update(update_data)
    else:
        update_payload = update_data

    update_payload["updated_at"] = datetime.now(timezone.utc)
    update_payload["updated_by"] = user_id

    await db.platform_settings.update_one({}, {"$set": update_payload})
    await redis.delete(THEME_CACHE_KEY)
    if "theme" in body.model_dump(exclude_none=True):
        await publish("settings.theme_updated", {"theme": body.theme.model_dump(exclude_none=True)})
    return {"updated": True}
