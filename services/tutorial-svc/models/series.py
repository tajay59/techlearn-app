"""Requests and responses for series (PRD section 6.5, Data Schema 5.20).

A series page is saved as a snapshot in `series_versions`, like a tutorial's
page tree: the reader gets the published snapshot only (ADR-0008, ADR-0009).
"""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from models.details import Difficulty

MAX_ITEMS = 50

SeriesTitle = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]
Summary = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]
WhatYouBuild = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]
ObjectIdStr = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{24}$")]
# Asset IDs are UUIDs (asset-svc); only the characters of one are accepted.
AssetId = Annotated[str, StringConstraints(pattern=r"^[0-9a-fA-F-]{1,64}$")]
SeriesSlug = Annotated[
    str, StringConstraints(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$", max_length=100)
]
Label = Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)]
SeriesStatus = Literal["draft", "in_review", "approved", "published", "archived"]


class SeriesItemIn(BaseModel):
    tutorial_id: ObjectIdStr


class SeriesContentIn(BaseModel):
    """What the series page says. The tutorials' titles are copied in by the
    server when the snapshot is saved, so they aren't sent."""

    title: SeriesTitle
    summary: Summary = ""
    what_you_build: WhatYouBuild = ""
    cover_asset_id: AssetId | None = None
    difficulty: Difficulty | None = None
    track_id: ObjectIdStr | None = None
    items: list[SeriesItemIn] = Field(default_factory=list, max_length=MAX_ITEMS)


class SeriesCreate(BaseModel):
    # Fixed once created (Data Schema 5.20): made from the title when left out.
    slug: SeriesSlug | None = None
    content: SeriesContentIn


class SeriesSave(BaseModel):
    # The version the editor started from: the save is refused (409) if
    # another save came first (decision C-10).
    base_version_number: int = Field(ge=0)
    label: Label | None = None
    content: SeriesContentIn


class PushLiveIn(BaseModel):
    version_id: ObjectIdStr


# ── Responses ────────────────────────────────────────────────────────────────


class SeriesItemOut(BaseModel):
    tutorial_id: str
    title: str


class SeriesContentOut(BaseModel):
    title: str
    summary: str = ""
    what_you_build: str = ""
    cover_asset_id: str | None = None
    difficulty: str | None = None
    track_id: str | None = None
    items: list[SeriesItemOut] = []


class SeriesWorkflowOut(BaseModel):
    status: SeriesStatus
    review_version_id: str | None = None
    approved_version_id: str | None = None
    published_version_id: str | None = None


class SeriesSummaryOut(BaseModel):
    """One series in the author's or editor's list."""

    id: str
    slug: str
    author_id: str
    status: SeriesStatus
    title: str
    tutorial_count: int
    latest_version_number: int
    published_at: datetime | None = None
    updated_at: datetime


class SeriesTutorialState(BaseModel):
    """A tutorial named in the editor's version, as it is now."""

    tutorial_id: str
    title: str  # the title in the snapshot
    current_title: str | None = None
    slug: str | None = None
    status: str | None = None  # None: the tutorial was deleted
    author_id: str | None = None
    author_name: str | None = None
    read_time_minutes: int | None = None


class SeriesEditorOut(BaseModel):
    id: str
    slug: str
    author_id: str
    author_gone: bool  # the account was deleted, so an admin submits it
    status: SeriesStatus
    workflow: SeriesWorkflowOut
    version_number: int
    version_id: str | None = None
    content: SeriesContentOut
    items: list[SeriesTutorialState]
    published_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class SeriesVersionOut(BaseModel):
    id: str
    version_number: int
    created_at: datetime
    created_by: str | None = None
    label: str | None = None


class SeriesSavedOut(BaseModel):
    version_id: str
    version_number: int


class AddableTutorialOut(BaseModel):
    id: str
    title: str
    slug: str
    status: str
    author_id: str
    author_name: str | None = None
    series_id: str | None = None


class TrackRef(BaseModel):
    id: str
    name: str
    slug: str


class PublicPart(BaseModel):
    """One tutorial on the public series page (SER-1, SER-5)."""

    number: int
    tutorial_id: str
    title: str
    # Set only for a published tutorial; a part without it is "coming soon".
    slug: str | None = None
    available: bool
    read_time_minutes: int | None = None
    difficulty: str | None = None


class PublicSeries(BaseModel):
    id: str
    slug: str
    title: str
    summary: str = ""
    what_you_build: str = ""
    cover_asset_id: str | None = None
    difficulty: str | None = None
    track: TrackRef | None = None
    total_minutes: int | None = None
    parts: list[PublicPart]
    published_at: datetime | None = None
    # Set only on a preview, which may show a version readers don't see yet.
    preview_version_number: int | None = None


class SeriesCard(BaseModel):
    """A published series in a list: home page, search (SER-4)."""

    id: str
    slug: str
    title: str
    summary: str = ""
    cover_asset_id: str | None = None
    difficulty: str | None = None
    category: str | None = None
    tutorial_count: int = 0
    published_at: datetime | None = None


class SeriesPageMeta(BaseModel):
    total: int
    page: int
    per_page: int
    pages: int


class SeriesCardPage(BaseModel):
    data: list[SeriesCard]
    meta: SeriesPageMeta
