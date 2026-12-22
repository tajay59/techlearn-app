import logging
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from config import settings
from db import mongodb
from db.indexes import create_indexes
from error_reporting import init_error_reporting
from kafka import producer
from routers import users

structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.stdlib.add_log_level,
        structlog.processors.JSONRenderer(),
    ]
)


logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s"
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
init_error_reporting("user-svc")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await mongodb.connect()
    await create_indexes()
    await producer.start()
    yield
    await producer.stop()
    await mongodb.disconnect()


# The built-in /docs, /redoc and /openapi.json pages: on in development, off
# in production (settings.api_docs_enabled, API_DOCS_ENABLED in the environment,
# off unless set; API reference GR-3). app.openapi() still builds the schema
# in code.
_API_DOCS = settings.api_docs_enabled
app = FastAPI(
    title="TechLearn User Service",
    lifespan=lifespan,
    redirect_slashes=False,
    docs_url="/docs" if _API_DOCS else None,
    redoc_url="/redoc" if _API_DOCS else None,
    openapi_url="/openapi.json" if _API_DOCS else None,
)
app.add_middleware(SecurityHeadersMiddleware)

app.include_router(users.router, prefix="/api/v1/users", tags=["users"])


@app.get("/api/v1/health")
async def health():
    checks: dict[str, str] = {}
    try:
        await mongodb.ping()
        checks["mongodb"] = "ok"
    except Exception:
        checks["mongodb"] = "error"
    all_ok = all(v == "ok" for v in checks.values())
    from fastapi.responses import JSONResponse

    return JSONResponse(
        status_code=200 if all_ok else 503,
        content={
            "service": "user-svc",
            "status": "ok" if all_ok else "degraded",
            "checks": checks,
        },
    )
