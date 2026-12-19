from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field, field_validator, ConfigDict


CategoryKey = Literal["mcu", "sensors", "pcbs", "cables", "tools"]
StockStatus = Literal["in_stock", "low", "backorder"]
BadgeKey    = Literal["staff_pick", "best_seller", "new", "bundle_savings", "workshop_favourite"]


class ProductCreate(BaseModel):
    sku:             str                    = Field(..., min_length=3, max_length=64, pattern=r"^[A-Za-z0-9\-_]+$")
    category:        CategoryKey
    name:            str                    = Field(..., min_length=1, max_length=200)
    description:     str                    = Field("", max_length=2000)
    tags:            List[str]              = Field(default_factory=list, max_length=20)
    price:           float                  = Field(..., ge=0, le=100_000)
    stock:           StockStatus            = "in_stock"
    stock_count:     Optional[int]          = Field(None, ge=0, le=100_000)
    badge:           Optional[BadgeKey]     = None
    bundle_savings:  Optional[int]          = Field(None, ge=0, le=10_000)
    tutorial_paths:  List[str]              = Field(default_factory=list, max_length=20)
    image_ids:       List[str]              = Field(default_factory=list, max_length=20)

    @field_validator("tags", "tutorial_paths")
    @classmethod
    def _strip_empties(cls, v: List[str]) -> List[str]:
        return [s.strip() for s in v if s and s.strip()]


class ProductUpdate(BaseModel):
    sku:             Optional[str]          = Field(None, min_length=3, max_length=64, pattern=r"^[A-Za-z0-9\-_]+$")
    category:        Optional[CategoryKey]  = None
    name:            Optional[str]          = Field(None, min_length=1, max_length=200)
    description:     Optional[str]          = Field(None, max_length=2000)
    tags:            Optional[List[str]]    = None
    price:           Optional[float]        = Field(None, ge=0, le=100_000)
    stock:           Optional[StockStatus]  = None
    stock_count:     Optional[int]          = Field(None, ge=0, le=100_000)
    badge:           Optional[BadgeKey]     = None
    bundle_savings:  Optional[int]          = Field(None, ge=0, le=10_000)
    tutorial_paths:  Optional[List[str]]    = None
    image_ids:       Optional[List[str]]    = None

    @field_validator("tags", "tutorial_paths")
    @classmethod
    def _strip_empties(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        if v is None:
            return v
        return [s.strip() for s in v if s and s.strip()]


class ProductResponse(BaseModel):
    id:              str
    sku:             str
    category:        str
    name:            str
    description:     str
    tags:            List[str]
    price:           float
    stock:           str
    stock_count:     Optional[int] = None
    badge:           Optional[str] = None
    bundle_savings:  Optional[int] = None
    tutorial_paths:  List[str]
    image_ids:       List[str]     = []
    is_active:       bool          = True
    created_at:      datetime
    updated_at:      datetime


class ProductListResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    items:     List[ProductResponse]
    total:     int
    page:      int
    page_size: int
    pages:     int
