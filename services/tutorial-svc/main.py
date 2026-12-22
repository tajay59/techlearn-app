import logging
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from fastapi import FastAPI, Query, WebSocket
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from config import settings
from db import mongodb, redis
from db.indexes import ensure_series_indexes
from error_reporting import init_error_reporting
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


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = (
            "geolocation=(), microphone=(), camera=()"
        )
        if request.url.scheme == "https":
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains"
            )
        return response


# Error reports to Sentry, off unless SENTRY_DSN is set (error_reporting.py).
# Started before the app is created, so the FastAPI integration sees it.
init_error_reporting("tutorial-svc")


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


@app.get("/api/v1/health")
async def health():
    checks: dict[str, str] = {}
    try:
        await mongodb.ping()
        checks["mongodb"] = "ok"
    except Exception:
        checks["mongodb"] = "error"
    try:
        await redis.get_redis().ping()
        checks["redis"] = "ok"
    except Exception:
        checks["redis"] = "error"
    try:
        await redis.get_cache().ping()
        checks["redis_cache"] = "ok"
    except Exception:
        checks["redis_cache"] = "error"
    all_ok = all(v == "ok" for v in checks.values())
    from fastapi.responses import JSONResponse

    return JSONResponse(
        status_code=200 if all_ok else 503,
        content={
            "service": "tutorial-svc",
            "status": "ok" if all_ok else "degraded",
            "checks": checks,
        },
    )
