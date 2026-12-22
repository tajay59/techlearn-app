import logging
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from fastapi import FastAPI, Query, WebSocket
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from starlette.requests import Request

from config import settings
from db import mongodb, redis
from db.indexes import ensure_series_indexes
from kafka import consumer, producer
from routers import (
    locks,
    notifications,
    pages,
    progress,
    publishing,
    series,
    simulation_sites,
    tracks,
    tutorials,
    versions,
)
from techlearn_common.web import SecurityHeadersMiddleware, add_health
from utils.default_tracks import DEFAULT_TRACKS
from websockets import hub

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s"
)


async def _ensure_tracks(db):
    await db.tracks.create_index("slug", unique=True)
    for track in DEFAULT_TRACKS:
        await db.tracks.update_one(
            {"slug": track["slug"]},
            {
                "$setOnInsert": {
                    **track,
                    "created_at": datetime.now(UTC),
                    "updated_at": datetime.now(UTC),
                }
            },
            upsert=True,
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    await mongodb.connect()
    await redis.connect()
    await hub.start()
    # Neither waits for Kafka: both connect in the background (TAD section 13.2).
    await producer.start()
    await consumer.start()
    await _ensure_tracks(mongodb.get_db())
    await ensure_series_indexes(mongodb.get_db())
    yield
    await consumer.stop()
    await producer.stop()
    await hub.stop()
    await redis.disconnect()
    await mongodb.disconnect()


# The built-in /docs, /redoc and /openapi.json pages: on in development, off
# in production (settings.api_docs_enabled, API_DOCS_ENABLED in the environment,
# off unless set; API reference GR-3). app.openapi() still builds the schema
# in code.
_API_DOCS = settings.api_docs_enabled
app = FastAPI(
    title="TechLearn Tutorial Service",
    lifespan=lifespan,
    redirect_slashes=False,
    docs_url="/docs" if _API_DOCS else None,
    redoc_url="/redoc" if _API_DOCS else None,
    openapi_url="/openapi.json" if _API_DOCS else None,
)
app.add_middleware(SecurityHeadersMiddleware)


@app.exception_handler(RequestValidationError)
async def refused_body(request: Request, exc: RequestValidationError):
    """FastAPI's own 422, which repeats the refused input. A page nested about
    1,000 levels deep can't be repeated (the encoder is recursive), so then the
    answer has the reasons alone."""
    try:
        return await request_validation_exception_handler(request, exc)
    except RecursionError:
        reasons = [
            {k: v for k, v in error.items() if k != "input"} for error in exc.errors()
        ]
        return await request_validation_exception_handler(
            request, RequestValidationError(reasons)
        )


# Before tutorials.router, whose /{tutorial_id} would take this path.
app.include_router(
    simulation_sites.router,
    prefix="/api/v1/tutorials/simulation-sites",
    tags=["simulation-sites"],
)
app.include_router(tutorials.router, prefix="/api/v1/tutorials", tags=["tutorials"])
app.include_router(pages.router, prefix="/api/v1/tutorials", tags=["page-tree"])
app.include_router(versions.router, prefix="/api/v1/tutorials", tags=["versions"])
app.include_router(publishing.router, prefix="/api/v1/tutorials", tags=["publishing"])
app.include_router(locks.router, prefix="/api/v1/tutorials", tags=["locks"])
app.include_router(progress.router, prefix="/api/v1/progress", tags=["progress"])
app.include_router(
    notifications.router, prefix="/api/v1/notifications", tags=["notifications"]
)
app.include_router(tracks.router, prefix="/api/v1/tracks", tags=["tracks"])
app.include_router(series.router, prefix="/api/v1/series", tags=["series"])


@app.websocket("/ws/notifications")
async def ws_notifications(
    websocket: WebSocket,
    ticket: str | None = Query(default=None),
):
    from websockets.notifications import notifications_ws

    await notifications_ws(websocket, ticket)


@app.websocket("/ws/mqtt")
async def ws_mqtt(
    websocket: WebSocket,
    broker_id: str = Query(...),
    topic: str = Query(...),
    ticket: str | None = Query(default=None),
):
    from websockets.mqtt_ws import mqtt_ws

    await mqtt_ws(websocket, broker_id, topic, ticket)


add_health(
    app,
    "tutorial-svc",
    {
        "mongodb": lambda: mongodb.ping(),
        "redis": lambda: redis.get_redis().ping(),
        "redis_cache": lambda: redis.get_cache().ping(),
    },
)
