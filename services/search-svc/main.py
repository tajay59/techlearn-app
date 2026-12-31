from contextlib import asynccontextmanager

from fastapi import FastAPI

from config import settings
from db import mongodb
from kafka import consumer
from routers import search
from techlearn_common.indexes import EVENT_INDEXES, ensure_indexes
from techlearn_common.logs import configure_logging
from techlearn_common.problems import add_problem_details
from techlearn_common.web import SecurityHeadersMiddleware, add_health

configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await mongodb.connect()
    await ensure_indexes(mongodb.get_db(), EVENT_INDEXES)
    await consumer.start()
    yield
    await consumer.stop()
    await mongodb.disconnect()


# The built-in /docs, /redoc and /openapi.json pages: on in development, off
# in production (settings.api_docs_enabled, API_DOCS_ENABLED in the environment,
# off unless set; API reference GR-3). app.openapi() still builds the schema
# in code.
_API_DOCS = settings.api_docs_enabled
app = FastAPI(
    title="TechLearn Search Service",
    lifespan=lifespan,
    redirect_slashes=False,
    docs_url="/docs" if _API_DOCS else None,
    redoc_url="/redoc" if _API_DOCS else None,
    openapi_url="/openapi.json" if _API_DOCS else None,
)
app.add_middleware(SecurityHeadersMiddleware)
add_problem_details(app)

app.include_router(search.router, prefix="/api/v1", tags=["search"])


add_health(
    app,
    "search-svc",
    {
        "mongodb": lambda: mongodb.ping(),
    },
)
