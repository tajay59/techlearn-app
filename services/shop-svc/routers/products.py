import hashlib
import json
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from config import settings
from db.mongodb import get_db
from db.redis import get_redis
from models.product import (
    ProductCreate,
    ProductResponse,
    ProductUpdate,
)
from techlearn_common.audit import changed_fields, record
from techlearn_common.mongo import object_id
from techlearn_common.paging import Page, Paging
from techlearn_common.problems import Problem
from techlearn_common.times import json_default
from utils.auth import get_current_user, require_admin

router = APIRouter()

PRODUCT_LIST_CACHE_TTL = 60  # seconds — all filtered queries
CATEGORIES_CACHE_KEY = "shop:categories"
CATEGORIES_CACHE_TTL = 60  # seconds
WAREHOUSE_CACHE_KEY = "shop:warehouse"
WAREHOUSE_CACHE_TTL = 30  # seconds

VALID_SORT_FIELDS = {"featured", "price_asc", "price_desc", "name"}


# ── Helpers ──────────────────────────────────────────────────────────────────


def _serialize(doc: dict) -> dict:
    doc["id"] = str(doc.pop("_id"))
    doc.setdefault("is_active", True)
    return doc


def _list_cache_key(
    category,
    stock,
    in_stock_only,
    used_in_tutorial,
    has_bundle,
    q,
    sort,
    page,
    per_page,
) -> str:
    fingerprint = json.dumps(
        [
            category,
            stock,
            in_stock_only,
            used_in_tutorial,
            has_bundle,
            q,
            sort,
            page,
            per_page,
        ],
        sort_keys=True,
    )
    digest = hashlib.md5(fingerprint.encode(), usedforsecurity=False).hexdigest()
    # v2: a cached answer from before contract 1.0.0 has another shape.
    return f"shop:products:v2:{digest}"


CACHE_CLEAR_BATCH = 500


async def _invalidate_list_caches(redis) -> None:
    """Wipe all product list caches, and the category and warehouse counters,
    on any change.

    (It used to loop on SCAN until the cursor equalled b"0", but redis-py
    returns an int, so the loop never ended and every product change hung
    until the proxy gave up after 60 seconds: API-1, TAD RISK-39. tutorial-svc
    had the same bug.)"""
    # The counters first, on their own, so they are cleared even if the scan fails.
    try:
        await redis.unlink(CATEGORIES_CACHE_KEY, WAREHOUSE_CACHE_KEY)
    except Exception:
        pass
    # Then the list pages, a batch at a time: anyone can add pages by searching,
    # and one command naming all of them would hold up the shared cache (Kong's
    # rate limits, pub/sub). UNLINK frees their memory in the background.
    try:
        batch: list[str] = []
        async for key in redis.scan_iter(
            match="shop:products:*", count=CACHE_CLEAR_BATCH
        ):
            batch.append(key)
            if len(batch) >= CACHE_CLEAR_BATCH:
                await redis.unlink(*batch)
                batch = []
        if batch:
            await redis.unlink(*batch)
    except Exception:
        pass


# ── Public — list / detail ───────────────────────────────────────────────────


@router.get("/products", response_model=Page[ProductResponse])
async def list_products(
    category: str | None = Query(default=None),
    stock: str | None = Query(default=None, description="in_stock | low | backorder"),
    in_stock_only: bool = Query(default=False),
    used_in_tutorial: bool = Query(default=False),
    has_bundle: bool = Query(default=False),
    q: str | None = Query(default=None, description="full-text search"),
    sort: str = Query(default="featured"),
    paging: Paging = Depends(),
    db=Depends(get_db),
    redis=Depends(get_redis),
):
    if sort not in VALID_SORT_FIELDS:
        sort = "featured"

    cache_key = _list_cache_key(
        category,
        stock,
        in_stock_only,
        used_in_tutorial,
        has_bundle,
        q,
        sort,
        paging.page,
        paging.per_page,
    )
    cached = await redis.get(cache_key)
    if cached:
        try:
            return json.loads(cached)
        except Exception:
            pass

    # Build a single $match that covers all filters (incl. text search)
    match: dict = {"is_active": True}
    if q and q.strip():
        match["$text"] = {"$search": q.strip()}
    if category and category != "all":
        match["category"] = category
    if stock:
        match["stock"] = stock
    if in_stock_only:
        match["stock"] = {"$in": ["in_stock", "low"]}
    if used_in_tutorial:
        match["tutorial_paths"] = {"$exists": True, "$ne": []}
    if has_bundle:
        match["badge"] = "bundle_savings"

    if sort == "price_asc":
        sort_stage = {"$sort": {"price": 1, "_id": 1}}
    elif sort == "price_desc":
        sort_stage = {"$sort": {"price": -1, "_id": 1}}
    elif sort == "name":
        sort_stage = {"$sort": {"name": 1, "_id": 1}}
    else:
        sort_stage = {"$sort": {"category": 1, "sku": 1}}

    pipeline = [
        {"$match": match},
        {
            "$facet": {
                "items": [
                    sort_stage,
                    {"$skip": paging.skip},
                    {"$limit": paging.per_page},
                ],
                "meta": [{"$count": "total"}],
            }
        },
    ]

    cursor = await db.shop_products.aggregate(pipeline)
    result = await cursor.to_list(length=1)
    facet = result[0] if result else {"items": [], "meta": []}

    total = facet["meta"][0]["total"] if facet["meta"] else 0
    items = [_serialize(d) for d in facet["items"]]
    payload = paging.answer(items, total)

    try:
        await redis.setex(
            cache_key, PRODUCT_LIST_CACHE_TTL, json.dumps(payload, default=json_default)
        )
    except Exception:
        pass

    return payload


@router.get("/categories")
async def list_categories(db=Depends(get_db), redis=Depends(get_redis)):
    """Return category counts for active products: { all, mcu, sensors, pcbs, cables, tools }."""
    cached = await redis.get(CATEGORIES_CACHE_KEY)
    if cached:
        try:
            return json.loads(cached)
        except Exception:
            pass

    pipeline = [
        {"$match": {"is_active": True}},
        {"$group": {"_id": "$category", "count": {"$sum": 1}}},
    ]
    cursor = await db.shop_products.aggregate(pipeline)
    rows = await cursor.to_list(length=20)

    counts: dict = {"all": 0}
    for r in rows:
        if r["_id"]:
            counts[r["_id"]] = r["count"]
            counts["all"] += r["count"]

    try:
        await redis.setex(
            CATEGORIES_CACHE_KEY, CATEGORIES_CACHE_TTL, json.dumps(counts)
        )
    except Exception:
        pass

    return counts


@router.get("/warehouse")
async def warehouse_stats(db=Depends(get_db), redis=Depends(get_redis)):
    """Return aggregate warehouse stats for the hero card."""
    cached = await redis.get(WAREHOUSE_CACHE_KEY)
    if cached:
        try:
            return json.loads(cached)
        except Exception:
            pass

    pipeline = [
        {"$match": {"is_active": True}},
        {
            "$group": {
                "_id": None,
                "total": {"$sum": 1},
                "in_stock": {
                    "$sum": {"$cond": [{"$eq": ["$stock", "in_stock"]}, 1, 0]}
                },
                "low": {"$sum": {"$cond": [{"$eq": ["$stock", "low"]}, 1, 0]}},
                "backorder": {
                    "$sum": {"$cond": [{"$eq": ["$stock", "backorder"]}, 1, 0]}
                },
                "categories": {"$addToSet": "$category"},
            }
        },
    ]
    cursor = await db.shop_products.aggregate(pipeline)
    rows = await cursor.to_list(length=1)
    agg = rows[0] if rows else {}

    stats = {
        "skus": agg.get("total", 0),
        "in_stock": agg.get("in_stock", 0),
        "low": agg.get("low", 0),
        "backorder": agg.get("backorder", 0),
        "categories": len([c for c in agg.get("categories", []) if c]),
        "same_day_cutoff": settings.same_day_cutoff,
        "lab_status": settings.lab_status,
        "lab_engineers": settings.lab_engineers,
    }

    try:
        await redis.setex(WAREHOUSE_CACHE_KEY, WAREHOUSE_CACHE_TTL, json.dumps(stats))
    except Exception:
        pass

    return stats


@router.get("/products/{product_id}", response_model=ProductResponse)
async def get_product(product_id: str, db=Depends(get_db)):
    doc = await db.shop_products.find_one(
        {"_id": object_id(product_id, "Product not found"), "is_active": True}
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Product not found")
    return _serialize(doc)


# ── Admin — create / update / delete ────────────────────────────────────────


@router.post(
    "/products", response_model=ProductResponse, status_code=status.HTTP_201_CREATED
)
async def create_product(
    body: ProductCreate,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
    redis=Depends(get_redis),
):
    _, role = current_user
    require_admin(role)

    now = datetime.now(UTC)
    doc = body.model_dump()
    doc["created_at"] = now
    doc["updated_at"] = now
    doc["is_active"] = True

    try:
        result = await db.shop_products.insert_one(doc)
    except DuplicateKeyError as exc:
        raise Problem(
            "already-exists", f"SKU '{body.sku}' already exists", field="sku"
        ) from exc

    doc["_id"] = result.inserted_id
    await record(
        db, current_user, "product.create", result.inserted_id, name=doc["name"]
    )
    await _invalidate_list_caches(redis)
    return _serialize(doc)


@router.put("/products/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: str,
    body: ProductUpdate,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
    redis=Depends(get_redis),
):
    _, role = current_user
    require_admin(role)

    updates = body.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")
    updates["updated_at"] = datetime.now(UTC)

    oid = object_id(product_id, "Product not found")
    try:
        before = await db.shop_products.find_one_and_update(
            {"_id": oid, "is_active": True},
            {"$set": updates},
            return_document=ReturnDocument.BEFORE,
        )
    except DuplicateKeyError as exc:
        raise Problem(
            "already-exists", "Another product already has that SKU", field="sku"
        ) from exc

    if not before:
        raise HTTPException(status_code=404, detail="Product not found")

    result = {**before, **updates}
    if changed := changed_fields(before, updates):
        await record(
            db,
            current_user,
            "product.update",
            oid,
            name=result["name"],
            changed_fields=changed,
        )
    await _invalidate_list_caches(redis)
    return _serialize(result)


@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: str,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
    redis=Depends(get_redis),
):
    _, role = current_user
    require_admin(role)

    oid = object_id(product_id, "Product not found")
    result = await db.shop_products.find_one_and_update(
        {"_id": oid, "is_active": True},
        {"$set": {"is_active": False, "updated_at": datetime.now(UTC)}},
    )
    if not result:
        raise HTTPException(status_code=404, detail="Product not found")

    await record(db, current_user, "product.delete", oid, name=result["name"])
    await _invalidate_list_caches(redis)
