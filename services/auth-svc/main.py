import logging
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI

from config import settings
from db import mongodb, redis
from kafka import producer
from routers import auth, invite, password_reset, register, second_factor
from techlearn_common.web import SecurityHeadersMiddleware, add_health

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


@asynccontextmanager
async def lifespan(app: FastAPI):
    await mongodb.connect()
    await redis.connect()
    await producer.start()
    yield
    await producer.stop()
    await redis.disconnect()
    await mongodb.disconnect()


# The built-in /docs, /redoc and /openapi.json pages: on in development, off
# in production (settings.api_docs_enabled, API_DOCS_ENABLED in the environment,
# off unless set; API reference GR-3). app.openapi() still builds the schema
# in code.
_API_DOCS = settings.api_docs_enabled
app = FastAPI(
    title="TechLearn Auth Service",
    lifespan=lifespan,
    redirect_slashes=False,
    docs_url="/docs" if _API_DOCS else None,
    redoc_url="/redoc" if _API_DOCS else None,
    openapi_url="/openapi.json" if _API_DOCS else None,
)
app.add_middleware(SecurityHeadersMiddleware)

app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(password_reset.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(register.router, prefix="/api/v1/auth/register", tags=["auth"])
app.include_router(second_factor.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(invite.router, prefix="/api/v1/auth/invite", tags=["auth"])


add_health(
    app,
    "auth-svc",
    {
        "mongodb": lambda: mongodb.ping(),
        "redis": lambda: redis.get_redis().ping(),
    },
)
