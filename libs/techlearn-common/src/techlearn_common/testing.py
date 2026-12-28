"""Pytest fixtures for the services' API tests (Test Strategy section 4.1, TD-1).

A service loads them in its `tests/conftest.py`:

    pytest_plugins = ["techlearn_common.testing"]

and an API test module marks itself `pytestmark = pytest.mark.asyncio`.

- `api`: an `httpx.AsyncClient` that calls the service's app in-process. The
  app's lifespan runs against a real MongoDB, in a database of its own that is
  dropped afterwards, and a real Redis, flushed before and after. Kafka is
  faked (`kafka_events`), and the service's Kafka consumer is not started.
- `db`: that test database, for setting up data and checking effects.
- `kafka_events`: the fake Kafka. The service's `EventProducer` records each
  event instead of sending it, never connects, and never drains the outbox.
  Every event must have the fields that all events carry (`event_id` and so on);
  they are checked and left out of what is recorded.
  Set `kafka_events.down = True` to make sends fail, so events go to the real
  `event_outbox` collection as they would with Kafka down.
- `tokens`: access tokens for a role, signed the way auth-svc signs them
  (`tokens.user("author").headers`).
- `overtake`: two pieces of work racing, one fixed step at a time. All of the
  second runs just before the first one's Nth database call.

MongoDB and Redis come from TEST_MONGO_URI and TEST_REDIS_URL: service
containers in CI, `tests/compose.test.yml` locally. There are no defaults, so a
test can never drop a database of a running stack by accident. Unset, the API
tests skip; unset in CI (where CI is set), they fail.

Run from a service's folder (`import main` is that service). This module is a
test helper: it ships in the package but no service imports it, and the
libraries it needs beyond pytest are imported only when a fixture runs.
"""

import copy
import importlib
import os
import secrets
import sys
import uuid
from collections import defaultdict
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pytest
import pytest_asyncio

MONGO_ENV = "TEST_MONGO_URI"
REDIS_ENV = "TEST_REDIS_URL"

# The private half of the TOKEN_PUBLIC_KEYS in the conftests: an all-zero key,
# so nobody mistakes it for a secret.
TEST_SIGNING_KEY = "A" * 43


# ---------------------------------------------------------------- tokens


def mint_access_token(
    key: str, role: str, sub: str | None = None, *, minutes: int = 15, **claims
) -> str:
    """An access token like the one auth-svc issues at sign-in
    (`utils/jwt.py` create_access_token): sub, role, sid, iss, type and exp,
    signed with the private key `key` (ADR-0029).
    Extra claims override these, for tests of refused tokens."""
    import jwt

    from techlearn_common.auth import ALGORITHM, key_id, load_private_key

    private = load_private_key(key)
    payload = {
        "sub": sub or new_user_id(),
        "role": role,
        "sid": secrets.token_hex(16),
        "iss": "techlearn-jwt",
        "type": "access",
        "exp": datetime.now(UTC) + timedelta(minutes=minutes),
        **claims,
    }
    return jwt.encode(
        payload,
        private,
        algorithm=ALGORITHM,
        headers={"kid": key_id(private.public_key())},
    )


def new_user_id() -> str:
    """A fresh id in the shape of a MongoDB ObjectId, as user ids are."""
    return secrets.token_hex(12)


@dataclass
class TestUser:
    __test__ = False  # not a test class, despite its name

    id: str
    role: str
    token: str
    headers: dict = field(init=False)

    def __post_init__(self):
        self.headers = {"Authorization": f"Bearer {self.token}"}


class Tokens:
    """Mints tokens with the test key pair, read when called. Services other
    than auth-svc have only the public key, so it can't come from settings."""

    def key(self) -> str:
        return os.environ.get("TOKEN_SIGNING_KEY") or TEST_SIGNING_KEY

    def user(self, role: str, sub: str | None = None, **claims) -> TestUser:
        sub = sub or new_user_id()
        return TestUser(sub, role, mint_access_token(self.key(), role, sub, **claims))


@pytest.fixture
def tokens() -> Tokens:
    return Tokens()


# ---------------------------------------------------------------- fake Kafka


class KafkaRecorder:
    """What the code published, in order, as (topic, payload) pairs."""

    def __init__(self):
        self.events: list[tuple[str, dict]] = []
        self.down = False

    @property
    def topics(self) -> list[str]:
        return [topic for topic, _ in self.events]

    def payloads(self, topic: str) -> list[dict]:
        return [payload for t, payload in self.events if t == topic]

    def clear(self) -> None:
        self.events.clear()


def own_fields(payload: dict) -> dict:
    """An event without the fields that every event carries, which must be there
    and well formed (docs/api/README.md, decision A-3)."""
    event = copy.deepcopy(payload)
    uuid.UUID(event.pop("event_id"))
    assert datetime.fromisoformat(event.pop("occurred_at")).utcoffset() == timedelta(0)
    assert event.pop("schema_version") >= 1
    return event


def _optional_module(name: str):
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as exc:
        if exc.name and name.startswith(exc.name):
            return None  # the service has no such module
        raise


async def _nothing(*_args, **_kwargs) -> None:
    return None


def fake_kafka(
    monkeypatch, events, recorder: KafkaRecorder | None = None
) -> KafkaRecorder:
    """Make one `EventProducer` record its events instead of sending them,
    and never connect or drain the outbox."""
    recorder = recorder or KafkaRecorder()

    async def send(topic: str, payload: dict) -> bool:
        event = own_fields(payload)
        if recorder.down:
            return False
        recorder.events.append((topic, event))
        return True

    # publish() and drain_once() call these through self, so the aliases the
    # routers imported (publish = events.publish) see the fakes too.
    monkeypatch.setattr(events, "_send", send)
    monkeypatch.setattr(events, "_connect", _nothing)
    monkeypatch.setattr(events, "_drain_forever", _nothing)
    return recorder


@pytest.fixture
def kafka_events(monkeypatch) -> KafkaRecorder:
    """The fake Kafka for the service's producer (`kafka/producer.py`,
    `events`). The consumer in `kafka/consumer.py`, if any, isn't started:
    test its handlers directly."""
    recorder = KafkaRecorder()
    producer = _optional_module("kafka.producer")
    events = getattr(producer, "events", None)
    if events is not None:
        fake_kafka(monkeypatch, events, recorder)
    consumer = _optional_module("kafka.consumer")
    if consumer is not None:
        for name in ("start", "stop"):
            if hasattr(consumer, name):
                monkeypatch.setattr(consumer, name, _nothing)
    return recorder


# ---------------------------------------------------------------- MongoDB, Redis, the app


def _required_url(env: str) -> str:
    url = os.environ.get(env, "")
    if not url:
        message = (
            f"{env} is not set: start tests/compose.test.yml and set {MONGO_ENV} and "
            f"{REDIS_ENV} (docs/CONTRIBUTING.md) to run the API tests"
        )
        if os.environ.get("CI"):
            pytest.fail(message)
        pytest.skip(message)
    return url


# As in the stack: the instance, and the user file with its rules (redis/)
REDIS_RULES = {"redis_url": "redis", "redis_cache_url": "redis-cache"}
REDIS_TEST_PASSWORD = "for-tests-only"  # noqa: S105 (the throwaway test Redis)


def redis_rules(service: str) -> dict[str, list[str]]:
    """By instance, what the service's user may do there."""
    folder = _repository() / "redis"
    rules: dict[str, list[str]] = {}
    for instance in REDIS_RULES.values():
        for line in (folder / f"{instance}.users").read_text("utf-8").splitlines():
            name, *words = line.split() or [""]
            if name == service.replace("-", "_"):
                rules[instance] = words
    return rules


def _repository() -> Path:
    here = Path.cwd().resolve()
    for folder in (here, *here.parents):
        if (folder / "redis" / "redis.users").is_file():
            return folder
    raise RuntimeError(f"no redis/redis.users above {here}")


def _redis_users(url: str) -> dict[str, str]:
    """Make the service's users in the test Redis, with the rights they have in
    the stack, and give the address for each instance. So a test fails when the
    service uses a key or a command that its user may not."""
    redis = importlib.import_module("redis")
    service = Path.cwd().name
    parts = urlsplit(url)
    addresses: dict[str, str] = {}
    with redis.Redis.from_url(url) as client:
        for instance, rules in redis_rules(service).items():
            user = f"{instance}.{service}"
            client.execute_command(
                "ACL", "SETUSER", user, "reset", "on", f">{REDIS_TEST_PASSWORD}",
                "+ping", "+client|setinfo",  # as redis/start.sh gives everyone
                "+select",  # TEST_REDIS_URL names a database
                *rules,
            )  # fmt: skip
            netloc = f"{user}:{REDIS_TEST_PASSWORD}@{parts.netloc}"
            addresses[instance] = urlunsplit(parts._replace(netloc=netloc))
    return addresses


@pytest.fixture
def test_database(monkeypatch) -> str:
    """Point the service's settings and MongoDB connection at a database of
    this test's own, and its Redis settings at the test Redis, signed in as the
    service's own user."""
    mongo_uri = _required_url(MONGO_ENV)
    redis_url = _required_url(REDIS_ENV)
    name = f"test_{uuid.uuid4().hex[:16]}"

    from config import settings  # the service's settings, from its folder

    monkeypatch.setattr(settings, "mongo_uri", mongo_uri)
    monkeypatch.setattr(settings, "mongo_db_name", name)
    if hasattr(settings, "redis_url"):
        addresses = _redis_users(redis_url)
        for attr, instance in REDIS_RULES.items():
            if hasattr(settings, attr):
                # A service that only uses the cache has it as its redis_url.
                address = addresses.get(instance) or addresses["redis-cache"]
                monkeypatch.setattr(settings, attr, address)
    mongodb = importlib.import_module("db.mongodb")
    connection = getattr(
        mongodb, "mongo", None
    )  # techlearn_common.mongo.MongoConnection
    if connection is not None:
        # Made at import, from the settings of that moment.
        monkeypatch.setattr(connection, "_uri", mongo_uri)
        monkeypatch.setattr(connection, "_db_name", name)
    return name


@asynccontextmanager
async def any_redis():
    """The test Redis with every right, for what only a test does: look at all
    keys, let time pass for one, or empty it."""
    import redis.asyncio as aioredis

    client = aioredis.from_url(_required_url(REDIS_ENV), decode_responses=True)
    try:
        yield client
    finally:
        await client.aclose()


async def empty_redis() -> None:
    if _optional_module("redis") is None:
        return  # the service doesn't use Redis
    async with any_redis() as client:
        await client.flushdb()


async def _drop_database(name: str) -> None:
    from pymongo import AsyncMongoClient

    client = AsyncMongoClient(os.environ[MONGO_ENV], serverSelectionTimeoutMS=5000)
    try:
        await client.drop_database(name)
    finally:
        await client.close()


TEST_WRITES = (
    "insert_one",
    "insert_many",
    "update_one",
    "update_many",
    "replace_one",
    "find_one_and_update",
)


@pytest.fixture
def made_by_tests(monkeypatch) -> dict[str, list]:
    """By collection, the documents that a test itself wrote or changed. They
    often have only the fields that the test is about."""
    ids: dict[str, list] = defaultdict(list)
    if _optional_module("pymongo") is None:
        return ids
    from pymongo.asynchronous.collection import AsyncCollection

    def noting(name, original):
        async def write(self, first, *args, **kwargs):
            mine = ids[self.name]
            if not name.startswith("insert"):
                mine += await self.distinct("_id", first)
            result = await original(self, first, *args, **kwargs)
            for one in ("inserted_id", "upserted_id"):
                mine.append(getattr(result, one, None))
            mine += getattr(result, "inserted_ids", [])
            return result

        def call(self, *args, **kwargs):
            caller = sys._getframe(1)
            while caller.f_back and caller.f_code.co_filename == __file__:
                caller = caller.f_back  # `overtake` below calls it for a test
            path = caller.f_code.co_filename.replace(os.sep, "/")
            doing = write if "/tests/" in path else original
            return doing(self, *args, **kwargs)

        return call

    for name in TEST_WRITES:
        original = getattr(AsyncCollection, name)
        monkeypatch.setattr(AsyncCollection, name, noting(name, original))
    return ids


async def _check_documents(database: str, made_by_tests: dict[str, list]) -> None:
    """Fail the test if the service left a document that doesn't fit its
    collection's schema (techlearn_common.schemas, DATA_SCHEMA D-8)."""
    from pymongo import AsyncMongoClient

    from techlearn_common.schemas import COLLECTIONS, misfits

    async with AsyncMongoClient(os.environ[MONGO_ENV]) as client:
        db = client[database]
        wrong = {
            name: found
            for name in COLLECTIONS
            if (found := await misfits(db, name, but_not=made_by_tests[name]))
        }
    if wrong:
        pytest.fail(f"documents that don't fit their schema: {wrong}", pytrace=False)


@pytest_asyncio.fixture
async def api(test_database, kafka_events, made_by_tests):
    """The service's app, started, behind an httpx client. What the service
    stored during the test must fit the collections' schemas."""
    import httpx

    main = importlib.import_module("main")  # the service in the current folder
    app = main.app
    await empty_redis()
    try:
        async with app.router.lifespan_context(app):
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(
                transport=transport, base_url="http://test"
            ) as client:
                yield client
        await _check_documents(test_database, made_by_tests)
    finally:
        await _drop_database(test_database)
        await empty_redis()


@pytest_asyncio.fixture
async def db(api):
    """The test database, through the service's own connection."""
    mongodb = importlib.import_module("db.mongodb")
    return mongodb.get_db()


# ---------------------------------------------------------------- races

# The collection calls `overtake` can stop at. `find` isn't one: it returns a
# cursor at once and reads nothing yet.
OVERTAKEN_CALLS = (
    "count_documents",
    "create_index",
    "delete_many",
    "delete_one",
    "drop_index",
    "find_one",
    "find_one_and_update",
    "insert_many",
    "insert_one",
    "update_many",
    "update_one",
)


@pytest.fixture
def overtake(monkeypatch):
    """`await overtake(work, other, at)` runs `work()`, and all of `other()`
    just before the database call number `at` (from 0) that `work` makes. It
    returns whether `work` got that far, so a test can go through every point
    where one worker could overtake another:

        at = 0
        while await overtake(seed, seed, at):
            ...  # check, then reset the database
            at += 1
    """
    from pymongo.asynchronous.collection import AsyncCollection

    async def run(work, other, at: int) -> bool:
        calls = 0
        overtaken = False

        def stopping(original):
            async def call(self, *args, **kwargs):
                nonlocal calls, overtaken
                if not overtaken:
                    if calls == at:
                        overtaken = True  # first, so other's own calls pass
                        await other()
                    calls += 1
                return await original(self, *args, **kwargs)

            return call

        with monkeypatch.context() as patch:
            for name in OVERTAKEN_CALLS:
                patch.setattr(
                    AsyncCollection, name, stopping(getattr(AsyncCollection, name))
                )
            await work()
        return overtaken

    return run
