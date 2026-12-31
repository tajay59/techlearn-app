from contextlib import asynccontextmanager

from fastapi import FastAPI

from config import settings
from db import mongodb, redis
from kafka import producer
from routers import font_pairings as font_pairings_router
from routers import settings as settings_router
from services.seeder import seed_defaults
from techlearn_common.bodies import LargeBodiesNeedSignIn
from techlearn_common.indexes import EVENT_INDEXES, ensure_indexes
from techlearn_common.logs import configure_logging
from techlearn_common.problems import add_problem_details
from techlearn_common.schemas import apply_schemas
from techlearn_common.web import SecurityHeadersMiddleware, add_health
from utils.auth import decode_access_token

configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await mongodb.connect()
    await apply_schemas(mongodb.get_db(), "settings-svc")
    await ensure_indexes(mongodb.get_db(), EVENT_INDEXES)
    await redis.connect()
    await producer.start()
    await seed_defaults()
    # Clear banner cache so any migrated URLs are served immediately
    await redis.get_redis().delete("cache:banners")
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
    title="TechLearn Settings Service",
    lifespan=lifespan,
    redirect_slashes=False,
    docs_url="/docs" if _API_DOCS else None,
    redoc_url="/redoc" if _API_DOCS else None,
    openapi_url="/openapi.json" if _API_DOCS else None,
)
app.add_middleware(LargeBodiesNeedSignIn, check=decode_access_token)
app.add_middleware(SecurityHeadersMiddleware)
add_problem_details(app)

app.include_router(settings_router.router, prefix="/api/v1/settings", tags=["settings"])
app.include_router(
    font_pairings_router.router, prefix="/api/v1/font-pairings", tags=["font-pairings"]
)


add_health(
    app,
    "settings-svc",
    {
        "mongodb": lambda: mongodb.ping(),
        "redis": lambda: redis.get_redis().ping(),
    },
)
