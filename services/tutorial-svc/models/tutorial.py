from datetime import datetime

from pydantic import BaseModel


class TutorialMetadata(BaseModel):
    difficulty: str | None = None  # beginner | intermediate | advanced
    read_time_minutes: int | None = None
    seo_title: str | None = None
    seo_description: str | None = None


class TutorialTheme(BaseModel):
    heading_font: str | None = None
    body_font: str | None = None


class TutorialResponse(BaseModel):
    id: str
    slug: str
    title: str
    subtitle: str
    description: str
    category: str
    tags: list[str]
    author_id: str
    author_name: str | None = None
    status: str
    published_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    metadata: TutorialMetadata = TutorialMetadata()
    theme: TutorialTheme | None = None
    # ADR-0009: the version readers see, and the ones pinned for review.
    published_version_id: str | None = None
    workflow: dict | None = None


class TrackCreate(BaseModel):
    name: str
    slug: str
    color: str = "#1f8a5b"
    description: str = ""
    order: int = 0


class TrackUpdate(BaseModel):
    name: str | None = None
    slug: str | None = None
    color: str | None = None
    description: str | None = None
    order: int | None = None


class TrackResponse(BaseModel):
    id: str
    name: str
    slug: str
    color: str
    description: str
    order: int
    tutorial_count: int = 0
