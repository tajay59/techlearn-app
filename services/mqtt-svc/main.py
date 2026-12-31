from contextlib import asynccontextmanager

from fastapi import FastAPI

from config import settings
from db import mongodb, redis
from db.indexes import INDEXES
from routers import brokers
from services import subscriber
from services.crypto import validate_fernet_key
from techlearn_common.bodies import LargeBodiesNeedSignIn
from techlearn_common.indexes import ensure_indexes
from techlearn_common.logs import configure_logging
from techlearn_common.problems import add_problem_details
from techlearn_common.web import SecurityHeadersMiddleware, add_health
from utils.auth import decode_access_token

configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    validate_fernet_key()
    await mongodb.connect()
    await ensure_indexes(mongodb.get_db(), INDEXES)
    await redis.connect()
    await subscriber.start()
    yield
    await subscriber.stop()
    await redis.disconnect()
    await mongodb.disconnect()


# The built-in /docs, /redoc and /openapi.json pages: on in development, off
# in production (settings.api_docs_enabled, API_DOCS_ENABLED in the environment,
# off unless set; API reference GR-3). app.openapi() still builds the schema
# in code.
_API_DOCS = settings.api_docs_enabled
app = FastAPI(
    title="TechLearn MQTT Service",
    lifespan=lifespan,
    redirect_slashes=False,
    docs_url="/docs" if _API_DOCS else None,
    redoc_url="/redoc" if _API_DOCS else None,
    openapi_url="/openapi.json" if _API_DOCS else None,
)
app.add_middleware(LargeBodiesNeedSignIn, check=decode_access_token)
app.add_middleware(SecurityHeadersMiddleware)
add_problem_details(app)

app.include_router(
    brokers.broker_router, prefix="/api/v1/mqtt/brokers", tags=["mqtt-brokers"]
)


add_health(
    app,
    "mqtt-svc",
    {
        "mongodb": lambda: mongodb.ping(),
        "redis": lambda: redis.get_redis().ping(),
    },
)
