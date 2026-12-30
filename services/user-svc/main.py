from contextlib import asynccontextmanager

from fastapi import FastAPI

from config import settings
from db import mongodb
from db.indexes import create_indexes
from kafka import producer
from routers import users
from techlearn_common.bodies import LargeBodiesNeedSignIn
from techlearn_common.logs import configure_logging
from techlearn_common.problems import add_problem_details
from techlearn_common.web import SecurityHeadersMiddleware, add_health
from utils import erasure
from utils.auth import decode_access_token

configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await mongodb.connect()
    await create_indexes()
    await producer.start()
    await erasure.finish_interrupted(mongodb.get_db(), producer.publish)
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
app.add_middleware(LargeBodiesNeedSignIn, check=decode_access_token)
app.add_middleware(SecurityHeadersMiddleware)
add_problem_details(app)

app.include_router(users.router, prefix="/api/v1/users", tags=["users"])


add_health(
    app,
    "user-svc",
    {
        "mongodb": lambda: mongodb.ping(),
    },
)
