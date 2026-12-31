from contextlib import asynccontextmanager

from fastapi import FastAPI

from config import settings
from db import mongodb, redis
from routers import products as products_router
from services.seeder import ensure_indexes, seed_products
from techlearn_common.bodies import LargeBodiesNeedSignIn
from techlearn_common.logs import configure_logging
from techlearn_common.problems import add_problem_details
from techlearn_common.schemas import apply_schemas
from techlearn_common.web import SecurityHeadersMiddleware, add_health
from utils.auth import decode_access_token

configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await mongodb.connect()
    await redis.connect()
    await apply_schemas(mongodb.get_db(), "shop-svc")
    await ensure_indexes()
    await seed_products()
    yield
    await redis.disconnect()
    await mongodb.disconnect()


# The built-in /docs, /redoc and /openapi.json pages: on in development, off
# in production (settings.api_docs_enabled, API_DOCS_ENABLED in the environment,
# off unless set; API reference GR-3). app.openapi() still builds the schema
# in code.
_API_DOCS = settings.api_docs_enabled
app = FastAPI(
    title="TechLearn Shop Service",
    lifespan=lifespan,
    redirect_slashes=False,
    docs_url="/docs" if _API_DOCS else None,
    redoc_url="/redoc" if _API_DOCS else None,
    openapi_url="/openapi.json" if _API_DOCS else None,
)
app.add_middleware(LargeBodiesNeedSignIn, check=decode_access_token)
app.add_middleware(SecurityHeadersMiddleware)
add_problem_details(app)

app.include_router(products_router.router, prefix="/api/v1/shop", tags=["shop"])


add_health(
    app,
    "shop-svc",
    {
        "mongodb": lambda: mongodb.ping(),
        "redis": lambda: redis.get_redis().ping(),
    },
)
