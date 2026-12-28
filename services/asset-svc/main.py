from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request

from config import settings
from db import mongodb, redis
from db.mongodb import get_db
from kafka import producer
from routers import assets
from routers.assets import _serve
from techlearn_common.bodies import LargeBodiesNeedSignIn
from techlearn_common.logs import configure_logging
from techlearn_common.problems import add_problem_details
from techlearn_common.web import SecurityHeadersMiddleware, add_health
from utils.auth import decode_access_token

configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Dedicated pool for CPU-bound image/PDF processing.
    # max_workers=2 keeps the web process responsive under concurrent uploads.
    app.state.image_executor = ThreadPoolExecutor(
        max_workers=2, thread_name_prefix="img"
    )
    await mongodb.connect()
    await redis.connect()
    await producer.start()
    db = mongodb.get_db()

    # Full-text search on name (kept from original)
    await db.assets.create_index([("original_name", "text")])

    # Compound: dedup lookup — covers content_hash + deleted_at together
    await db.assets.create_index(
        [("content_hash", 1), ("deleted_at", 1)],
        name="assets_content_hash_deleted",
    )

    # Compound: default list query (deleted_at filter + type filter + sort by upload time)
    await db.assets.create_index(
        [("deleted_at", 1), ("asset_type", 1), ("uploaded_at", -1)],
        name="assets_list_type_time",
    )

    # Compound: purpose filter
    await db.assets.create_index(
        [("deleted_at", 1), ("purpose", 1), ("uploaded_at", -1)],
        name="assets_list_purpose_time",
    )

    # Compound: tag filter
    await db.assets.create_index(
        [("deleted_at", 1), ("tags", 1), ("uploaded_at", -1)],
        name="assets_list_tag_time",
    )

    # Compound: per-user listing (learner role sees only own assets)
    await db.assets.create_index(
        [("uploaded_by", 1), ("deleted_at", 1), ("uploaded_at", -1)],
        name="assets_user_deleted_time",
    )

    # Trash query: deleted_at set, sorted descending
    await db.assets.create_index(
        [("deleted_at", -1)],
        name="assets_trash_time",
    )

    # asset_refs indexes (unchanged)
    await db.asset_refs.create_index([("asset_id", 1)])
    await db.asset_refs.create_index(
        [("asset_id", 1), ("tutorial_id", 1), ("block_id", 1)],
        unique=True,
    )

    yield
    app.state.image_executor.shutdown(wait=True)
    await producer.stop()
    await redis.disconnect()
    await mongodb.disconnect()


# The built-in /docs, /redoc and /openapi.json pages: on in development, off
# in production (settings.api_docs_enabled, API_DOCS_ENABLED in the environment,
# off unless set; API reference GR-3). app.openapi() still builds the schema
# in code.
_API_DOCS = settings.api_docs_enabled
app = FastAPI(
    title="TechLearn Asset Service",
    lifespan=lifespan,
    redirect_slashes=False,
    docs_url="/docs" if _API_DOCS else None,
    redoc_url="/redoc" if _API_DOCS else None,
    openapi_url="/openapi.json" if _API_DOCS else None,
)
app.add_middleware(LargeBodiesNeedSignIn, check=decode_access_token)
app.add_middleware(SecurityHeadersMiddleware)
add_problem_details(app)

app.include_router(assets.router, prefix="/api/v1/assets", tags=["assets"])


add_health(
    app,
    "asset-svc",
    {
        "mongodb": lambda: mongodb.ping(),
        "redis": lambda: redis.get_redis().ping(),
    },
)


# CDN-style short URL: GET /media/{asset_id}
# Fully public — no auth required. Assets embedded in published tutorials
# are intentionally public content (equivalent to a static file server).
@app.get("/media/{asset_id}")
async def serve_media(
    asset_id: str,
    request: Request,
    variant: str = "optimized",
):
    db = get_db()
    asset = await db.assets.find_one({"_id": asset_id, "deleted_at": None})
    if not asset:
        raise HTTPException(status_code=404)
    return await _serve(asset_id, variant, request, db, public=True)
