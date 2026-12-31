# techlearn-common

Code shared by TechLearn's Python services, instead of a copy in each one ([ADR-0028](../../docs/adr/0028-shared-python-package.md), roadmap P1-4).

| Module | Extra | What it holds |
|---|---|---|
| `techlearn_common.auth` | `auth` | `AccessTokenVerifier`: the access-token check with auth-svc's public keys (EdDSA only, [ADR-0029](../../docs/adr/0029-ed25519-token-signing.md)) and the `get_current_user` dependency; `require_admin`; reading the Ed25519 keys and computing their IDs |
| `techlearn_common.events` | `kafka` | `EventProducer`: the Kafka producer with its `event_outbox` fallback (TAD RISK-14); `start`, `stop`, `publish` (never raises), `drain_once` |
| `techlearn_common.kafka` | none | `connection`: the options with which a service signs in to Kafka as its own user ([ADR-0033](../../docs/adr/0033-a-user-for-each-service-on-redis-and-kafka.md)) |
| `techlearn_common.event_fields` | none | What every event carries (`event_id`, `occurred_at`, `schema_version`) and its message key; the producer adds them |
| `techlearn_common.consumer` | `kafka` | `EventConsumer`: runs a service's event handler in the background: drop an event already handled (`handled_events`), commit after handling, three retries, then `event_dead_letters` without secret fields (TAD RISK-14); `start`, `stop` |
| `techlearn_common.logs` | none | `configure_logging`: every log line, uvicorn's, Celery's and the libraries' included, as one JSON object on stdout, without secrets or personal data (CONTRIBUTING 5.9). The images give its `log_config.json` to uvicorn |
| `techlearn_common.sessions` | `mongo` | `end_sessions`: ends one or all of a person's sign-in sessions and publishes `session.ended` ([ADR-0030](../../docs/adr/0030-session-records-and-short-access-tokens.md)) |
| `techlearn_common.mongo` | `mongo` | `MongoConnection`: the service's PyMongo async client, with the same timeouts and pool sizes everywhere; `connect`, `disconnect`, `get_db`, `ping`. `object_id`: an ID from a request, or a 404. `reference`: how a reference to a user or tutorial is stored; `either_form`: a filter that finds it however it is stored. `Database` and `Document`, the types of what they give |
| `techlearn_common.emails` | `mongo`, FastAPI | E-mail addresses in small letters: `EmailAddress` for a request's body, `normalise`, and `find_by_email`, which finds an account whatever the capitals (Data Schema C-3) |
| `techlearn_common.schemas` | `mongo` | The shape of every collection's documents, as MongoDB schemas. `apply_schemas`: gives a service's collections theirs, at start-up |
| `techlearn_common.indexes` | `mongo` | `ensure_indexes`: creates the indexes a service lists in its `db/indexes.py`, at start-up. `EVENT_INDEXES`: those of the events every service queues |
| `techlearn_common.problems` | FastAPI | Every error answer as an RFC 9457 problem: `Problem(kind, detail, **members)`, and `add_problem_details(app)` for `main.py` |
| `techlearn_common.audit` | `mongo` | `record` (and `record_sync` for Celery): adds an entry to the audit log after an action, tries again when that fails, and never raises |
| `techlearn_common.paging` | `mongo`, FastAPI | `Paging` and `Page`: `page`, `per_page` and the `{data, meta}` answer of every list |
| `techlearn_common.times` | none | `rfc3339`, `json_default`: times with their offset in JSON that a service writes itself, such as a cached answer |
| `techlearn_common.narrow` | none | `is_dict`, `is_list`: `isinstance` for data of unknown shape, in a form pyright's strict mode understands (CONTRIBUTING 5.1) |
| `techlearn_common.live_topics` | none | Which MQTT broker and topic pairs a page tree reads, for tutorial-svc's reader check and mqtt-svc's subscriber, and the Redis keys they share (Security SD-2) |
| `techlearn_common.page_tree` | none | `shown_blocks`: a stored page's blocks without the hidden ones, for what readers get and what search finds |
| `techlearn_common.web` | none | `SecurityHeadersMiddleware`, the headers every answer carries; `add_health`: the `GET /api/v1/health` that Docker's health check asks |
| `techlearn_common.testing` | none: the service's dev group has what it needs | Pytest fixtures for the services' API tests (Test Strategy 4.1): `api`, `db`, `kafka_events`, `tokens`, `overtake`. Loaded by a service's `tests/conftest.py`; never imported by a service |

## Using it in a service

`pyproject.toml` lists it as a path dependency:

```toml
dependencies = ["techlearn-common[auth,kafka,mongo]", ...]  # the extras it uses

[tool.uv.sources]
techlearn-common = { path = "../../libs/techlearn-common", editable = true }
```

The service configures each part in a short module of its own, and the rest of its code imports from there as before. `utils/auth.py`:

```python
from techlearn_common.auth import AccessTokenVerifier, require_admin
from config import settings

verifier = AccessTokenVerifier(settings.token_public_keys)
decode_access_token = verifier.decode
get_current_user = verifier.current_user
```

`db/mongodb.py`:

```python
from techlearn_common.mongo import MongoConnection
from config import settings

mongo = MongoConnection(settings.mongo_uri, settings.mongo_db_name)
connect = mongo.connect
disconnect = mongo.disconnect
get_db = mongo.get_db
ping = mongo.ping
```

`kafka/producer.py`, with the topics this service creates itself:

```python
from techlearn_common.events import EventProducer
from config import settings
from db.mongodb import get_db

ENSURE_TOPICS = {"email.otp": {"retention.ms": str(60 * 60 * 1000)}}

events = EventProducer(
    settings.kafka_bootstrap_servers,
    get_db,
    ENSURE_TOPICS,
    username=settings.kafka_username,
    password=settings.kafka_password,
)
start = events.start
stop = events.stop
publish = events.publish
drain_once = events.drain_once
```

`kafka/consumer.py`, after the handler:

```python
from techlearn_common.consumer import EventConsumer

TOPICS = ["tutorial.saved", "tutorial.published"]


async def _handle(topic: str, payload: dict) -> None: ...


events = EventConsumer(
    settings.kafka_bootstrap_servers,
    get_db,
    "search-svc",
    TOPICS,
    _handle,
    username=settings.kafka_username,
    password=settings.kafka_password,
)
start = events.start
stop = events.stop
```

`main.py`, with a check for each database this service needs to work:

```python
from techlearn_common.logs import configure_logging
from techlearn_common.web import SecurityHeadersMiddleware, add_health

configure_logging()
...
app.add_middleware(SecurityHeadersMiddleware)
add_health(app, "user-svc", {"mongodb": lambda: mongodb.ping()})
```

The tests run in this folder, and from a service's folder with `TL_IMPL=service`, through that service's modules (CI does both):

```sh
cd services/user-svc && TL_IMPL=service uv run pytest ../../libs/techlearn-common/tests -q
```

The images get this folder as a second build context named `common` (`additional_contexts` in `docker-compose.yml`, `build-contexts` in the release workflow). The Dockerfile copies it to `/build/libs/techlearn-common`, installs the service's dependencies from `/build/services/app`, where `../../libs/techlearn-common` points to it, with `--no-editable`, then deletes `/build`.

## Changing it

A change here reaches every service, so run every service's tests, not only this folder's:

```sh
cd libs/techlearn-common && uv run --all-extras pytest -q
```

A new dependency goes into the extra that needs it in `pyproject.toml` here, then `uv lock` in this folder and in every service folder.
