from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class TutorialMetadata(BaseModel):
    difficulty: Optional[str] = None          # beginner | intermediate | advanced
    read_time_minutes: Optional[int] = None
    seo_title: Optional[str] = None
    seo_description: Optional[str] = None


class TutorialTheme(BaseModel):
    heading_font: Optional[str] = None
    body_font: Optional[str] = None


class TutorialResponse(BaseModel):
    id: str
    slug: str
    title: str
    subtitle: str
    description: str
    category: str
    tags: List[str]
    author_id: str
    author_name: Optional[str] = None
    status: str
    published_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    metadata: TutorialMetadata = TutorialMetadata()
    theme: Optional[TutorialTheme] = None
    # ADR-0009: the version readers see, and the ones pinned for review.
    published_version_id: Optional[str] = None
    workflow: Optional[dict] = None


class TrackCreate(BaseModel):
    name: str
    slug: str
    color: str = "#1f8a5b"
    description: str = ""
    order: int = 0


class TrackUpdate(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    color: Optional[str] = None
    description: Optional[str] = None
    order: Optional[int] = None


class TrackResponse(BaseModel):
    id: str
    name: str
    slug: str
    color: str
    description: str
    order: int
    tutorial_count: int = 0
