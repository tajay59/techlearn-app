from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

CategoryKey = Literal["mcu", "sensors", "pcbs", "cables", "tools"]
StockStatus = Literal["in_stock", "low", "backorder"]
BadgeKey = Literal[
    "staff_pick", "best_seller", "new", "bundle_savings", "workshop_favourite"
]


class ProductCreate(BaseModel):
    sku: str = Field(..., min_length=3, max_length=64, pattern=r"^[A-Za-z0-9\-_]+$")
    category: CategoryKey
    name: str = Field(..., min_length=1, max_length=200)
    description: str = Field("", max_length=2000)
    tags: list[str] = Field(default_factory=list, max_length=20)
    price: float = Field(..., ge=0, le=100_000)
    stock: StockStatus = "in_stock"
    stock_count: int | None = Field(None, ge=0, le=100_000)
    badge: BadgeKey | None = None
    bundle_savings: int | None = Field(None, ge=0, le=10_000)
    tutorial_paths: list[str] = Field(default_factory=list, max_length=20)
    image_ids: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("tags", "tutorial_paths")
    @classmethod
    def _strip_empties(cls, v: list[str]) -> list[str]:
        return [s.strip() for s in v if s and s.strip()]


class ProductUpdate(BaseModel):
    sku: str | None = Field(
        None, min_length=3, max_length=64, pattern=r"^[A-Za-z0-9\-_]+$"
    )
    category: CategoryKey | None = None
    name: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = Field(None, max_length=2000)
    tags: list[str] | None = None
    price: float | None = Field(None, ge=0, le=100_000)
    stock: StockStatus | None = None
    stock_count: int | None = Field(None, ge=0, le=100_000)
    badge: BadgeKey | None = None
    bundle_savings: int | None = Field(None, ge=0, le=10_000)
    tutorial_paths: list[str] | None = None
    image_ids: list[str] | None = None

    @field_validator(
        "sku",
        "category",
        "name",
        "description",
        "tags",
        "price",
        "stock",
        "tutorial_paths",
        "image_ids",
    )
    @classmethod
    def _not_null(cls, v):
        # Every product has these (Data Schema 5.15): leaving one out keeps its
        # value, but null would be stored, and no list with it could be shown.
        if v is None:
            raise ValueError("must not be null; leave it out to keep its value")
        return v

    @field_validator("tags", "tutorial_paths")
    @classmethod
    def _strip_empties(cls, v: list[str]) -> list[str]:
        return [s.strip() for s in v if s and s.strip()]


class ProductResponse(BaseModel):
    id: str
    sku: str
    category: str
    name: str
    description: str
    tags: list[str]
    price: float
    stock: str
    stock_count: int | None = None
    badge: str | None = None
    bundle_savings: int | None = None
    tutorial_paths: list[str]
    image_ids: list[str] = []
    is_active: bool = True
    created_at: datetime
    updated_at: datetime


class ProductListResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items: list[ProductResponse]
    total: int
    page: int
    page_size: int
    pages: int
