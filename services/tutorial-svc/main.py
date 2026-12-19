import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from fastapi import FastAPI, WebSocket, Query
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from db import mongodb, redis
from kafka import producer, consumer
from routers import tutorials, pages, versions, publishing, locks, progress, notifications, tracks
from websockets import hub

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


DEFAULT_TRACKS = [
    {"name": "Vue",      "slug": "vue",      "color": "#2e62e8", "description": "Reactivity, composables, component patterns and real-time data bindings for Vue 3.", "order": 1},
    {"name": "IoT",      "slug": "iot",      "color": "#2e62e8", "description": "MQTT, sensor protocols, ESP32 firmware and browser dashboards for live instrument data.", "order": 2},
    {"name": "Security", "slug": "security", "color": "#dc2626", "description": "Auth flows, JWT hardening, secrets management and OWASP top-10 mitigations in practice.", "order": 3},
    {"name": "Pedagogy", "slug": "pedagogy", "color": "#1e9a4a", "description": "How we design tutorials — progress metrics, block-first authoring and reader feedback loops.", "order": 4},
    {"name": "Writing",  "slug": "writing",  "color": "#d97706", "description": "Technical writing craft: tone, structure, code-prose balance and the Mainline style guide.", "order": 5},
    {"name": "Platform", "slug": "platform", "color": "#7c3aed", "description": "The internals of TechLearn — builder, MQTT bridges, asset pipeline and platform architecture.", "order": 6},
]



async def _ensure_tracks(db):
    await db.tracks.create_index("slug", unique=True)
    for track in DEFAULT_TRACKS:
        await db.tracks.update_one(
            {"slug": track["slug"]},
            {"$setOnInsert": {
                **track,
                "created_at": datetime.now(timezone.utc),
                "updated_at": datetime.now(timezone.utc),
            }},
            upsert=True,
        )


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        if request.url.scheme == "https":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response


@asynccontextmanager
async def lifespan(app: FastAPI):
    await mongodb.connect()
    await redis.connect()
    await hub.start()
    # Neither waits for Kafka: both connect in the background (TAD section 13.2).
    await producer.start()
    await consumer.start()
    await _ensure_tracks(mongodb.get_db())
    yield
    await consumer.stop()
    await producer.stop()
    await hub.stop()
    await redis.disconnect()
    await mongodb.disconnect()


app = FastAPI(title="TechLearn Tutorial Service", lifespan=lifespan, redirect_slashes=False)
app.add_middleware(SecurityHeadersMiddleware)

app.include_router(tutorials.router,     prefix="/api/v1/tutorials",       tags=["tutorials"])
app.include_router(pages.router,         prefix="/api/v1/tutorials",       tags=["page-tree"])
app.include_router(versions.router,      prefix="/api/v1/tutorials",       tags=["versions"])
app.include_router(publishing.router,    prefix="/api/v1/tutorials",       tags=["publishing"])
app.include_router(locks.router,         prefix="/api/v1/tutorials",       tags=["locks"])
app.include_router(progress.router,      prefix="/api/v1/progress",        tags=["progress"])
app.include_router(notifications.router, prefix="/api/v1/notifications",   tags=["notifications"])
app.include_router(tracks.router,        prefix="/api/v1/tracks",          tags=["tracks"])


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
):
    from websockets.mqtt_ws import mqtt_ws
    await mqtt_ws(websocket, broker_id, topic)


@app.get("/api/v1/health")
async def health():
    checks: dict[str, str] = {}
    try:
        await mongodb.client.admin.command("ping")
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
        content={"service": "tutorial-svc", "status": "ok" if all_ok else "degraded", "checks": checks},
    )
