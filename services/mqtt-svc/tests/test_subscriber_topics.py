"""The subscriber asks brokers only for the topics in use (Security model SD-2),
never for every topic, and keeps what it has when it can't tell."""

import asyncio
import time

import aiomqtt
import pytest

from services import subscriber
from techlearn_common.live_topics import REQUESTED_KEY, REQUESTED_TTL, REV_KEY, pair


def run(coro):
    return asyncio.run(coro)


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    monkeypatch.setattr(subscriber, "_wanted", None)
    monkeypatch.setattr(subscriber, "_rev_seen", None)
    monkeypatch.setattr(subscriber, "_built_at", 0.0)
    monkeypatch.setattr(subscriber, "_tasks", {})
    monkeypatch.setattr(subscriber, "_changed", {})
    monkeypatch.setattr(subscriber, "_connected", set())


class Cursor:
    def __init__(self, docs):
        self.docs = docs

    async def to_list(self, length=None):
        return self.docs

    async def __aiter__(self):
        for d in self.docs:
            yield d


class Collection:
    def __init__(self, find, aggregate=None):
        self.find = lambda *a: Cursor(find(*a))
        self._aggregate = aggregate

    async def aggregate(self, *a):
        return Cursor(self._aggregate(*a))


def tree(*topics, broker="b1"):
    return {
        "layout": [
            {"type": "mqtt_value", "props": {"brokerId": broker, "topic": t}}
            for t in topics
        ]
    }


class Db:
    """versions: {id: (tutorial_id, number, page_tree)}"""

    def __init__(self, tutorials=(), versions=None, brokers=("b1", "b2")):
        self.builds = 0
        self.down = False
        versions = versions or {}

        def find_tutorials(query, projection):
            if self.down:
                raise ConnectionError("database down")
            self.builds += 1
            assert query == {"status": {"$ne": "archived"}}
            return [t for t in tutorials if t["status"] != "archived"]

        def find_versions(query, projection):
            return [
                {"_id": i, "page_tree": versions[i][2]} for i in query["_id"]["$in"]
            ]

        def latest(pipeline):
            newest = {}
            for i, (tutorial, number, _) in versions.items():
                if tutorial not in newest or number > versions[newest[tutorial]][1]:
                    newest[tutorial] = i
            return [{"_id": t, "latest": i} for t, i in newest.items()]

        self.tutorials = Collection(find_tutorials)
        self.versions = Collection(find_versions, latest)
        self.mqtt_brokers = Collection(lambda query: [{"_id": b} for b in brokers])


class Redis:
    def __init__(self, requested=None):
        self.values, self.requested = {}, dict(requested or {})

    async def get(self, key):
        return self.values.get(key)

    async def set(self, key, value, ex=None):
        self.values[key] = value

    async def zremrangebyscore(self, key, low, high):
        assert (key, low) == (REQUESTED_KEY, "-inf")
        self.requested = {m: t for m, t in self.requested.items() if t > high}

    async def zrevrange(self, key, first, last):
        assert key == REQUESTED_KEY
        return sorted(self.requested, key=self.requested.get, reverse=True)[
            first : last + 1
        ]


class Client:
    def __init__(self, refuse=(), fail=()):
        self.calls, self.refuse, self.fail = [], refuse, fail

    async def subscribe(self, topic, qos=0):
        self.calls.append(("+", topic))
        if topic in self.fail:
            raise aiomqtt.MqttError("timed out")
        return (128,) if topic in self.refuse else (qos,)

    async def unsubscribe(self, topic):
        self.calls.append(("-", topic))


# --- which topics are in use --------------------------------------------------


def test_published_latest_and_reviewed_versions_count():
    db = Db(
        tutorials=[
            {"_id": "t1", "status": "published", "published_version_id": "v1"},
            {
                "_id": "t2",
                "status": "in_review",
                "workflow": {"review_version_id": "v4"},
            },
            {"_id": "t3", "status": "archived", "published_version_id": "v6"},
            {
                "_id": "t4",
                "status": "draft",
                "published_version_id": "v7",
            },  # unpublished
        ],
        versions={
            "v1": ("t1", 1, tree("live")),
            "v2": ("t1", 2, tree("old/edit")),
            "v3": ("t1", 3, tree("new/edit")),
            "v4": ("t2", 1, tree("review")),
            "v5": ("t2", 2, tree("after/review", broker="b2")),
            "v6": ("t3", 1, tree("archived")),
            "v7": ("t4", 1, tree("was/live")),
            "v8": ("t4", 2, tree("draft")),
            "v9": ("deleted", 1, tree("deleted")),
        },
    )
    assert run(subscriber.topics_in_use(db, Redis())) == {
        "b1": {"live", "new/edit", "review", "draft"},
        "b2": {"after/review"},
    }


def test_recently_opened_topics_count():
    now = int(time.time())
    redis = Redis(
        {
            pair("b1", "typed/just/now"): now,
            pair("b1", "typed/yesterday"): now - REQUESTED_TTL - 5,
        }
    )
    assert run(subscriber.topics_in_use(Db(), redis)) == {"b1": {"typed/just/now"}}


def test_wildcards_are_never_in_use():
    db = Db(
        [{"_id": "t1", "status": "draft"}],
        {"v1": ("t1", 1, tree("#", "lab/#", "lab/+", "lab/temp"))},
    )
    assert run(
        subscriber.topics_in_use(db, Redis({pair("b2", "#"): int(time.time())}))
    ) == {"b1": {"lab/temp"}}


# --- when the list is rebuilt --------------------------------------------------


def one_topic():
    return Db([{"_id": "t1", "status": "draft"}], {"v1": ("t1", 1, tree("lab/temp"))})


def test_the_list_is_rebuilt_only_after_a_change_or_a_while(monkeypatch):
    db, redis = one_topic(), Redis()

    async def refresh():
        await subscriber._refresh_topics(db, redis)

    run(refresh())
    run(refresh())
    assert db.builds == 1
    redis.values[REV_KEY] = "1"
    run(refresh())
    assert db.builds == 2
    monkeypatch.setattr(
        subscriber, "_built_at", time.monotonic() - subscriber.REFRESH_EVERY - 1
    )
    run(refresh())
    assert db.builds == 3


def test_an_error_keeps_the_current_topics():
    db, redis = one_topic(), Redis()
    run(subscriber._refresh_topics(db, redis))
    db.down, redis.values[REV_KEY] = True, "1"
    run(subscriber._refresh_topics(db, redis))
    assert subscriber._wanted == {"b1": {"lab/temp"}}
    db.down = False
    run(subscriber._refresh_topics(db, redis))  # the change wasn't lost
    assert db.builds == 2


# --- which brokers are connected -----------------------------------------------


def reconcile(monkeypatch, db, redis):
    started = []

    async def subscribe(broker_id, broker):
        started.append(broker_id)
        await asyncio.Event().wait()

    async def go():
        await subscriber._reconcile()
        await asyncio.sleep(0)
        for task in subscriber._tasks.values():
            task.cancel()

    monkeypatch.setattr(subscriber, "_subscribe", subscribe)
    monkeypatch.setattr(subscriber, "get_db", lambda: db)
    monkeypatch.setattr(subscriber, "get_redis", lambda: redis)
    run(go())
    return started


def test_only_brokers_with_topics_in_use_are_connected(monkeypatch):
    redis = Redis()
    assert reconcile(monkeypatch, one_topic(), redis) == ["b1"]
    assert redis.values == {"mqtt:bridge:b2:state": "idle"}


def test_nothing_is_connected_while_the_topics_are_unknown(monkeypatch):
    db, redis = one_topic(), Redis()
    db.down = True
    assert reconcile(monkeypatch, db, redis) == []
    assert redis.values == {}


# --- an open connection --------------------------------------------------------


def test_only_the_difference_is_sent(monkeypatch):
    client, subscribed = Client(), {"a", "b"}
    monkeypatch.setattr(subscriber, "_wanted", {"b1": {"b", "c"}, "b2": {"other"}})
    assert run(subscriber._sync_topics(client, "b1", subscribed, 1))
    assert client.calls == [("-", "a"), ("+", "c")]
    assert subscribed == {"b", "c"}


def test_a_refused_topic_doesnt_stop_the_others(monkeypatch):
    client, subscribed = Client(refuse={"a"}, fail={"b"}), set()
    monkeypatch.setattr(subscriber, "_wanted", {"b1": {"a", "b", "c"}})
    assert not run(subscriber._sync_topics(client, "b1", subscribed, 1))
    assert subscribed == {"c"}


class Message:
    def __init__(self, topic):
        self.topic, self.payload = topic, b"21.5"


def test_a_connection_follows_changes_and_ignores_other_topics(monkeypatch):
    """The whole loop with a stand-in client: subscribes when it connects and
    when the topics change, and passes on only topics in use."""
    client, handled, arriving = Client(), [], None

    class Connection(Client):
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            async def messages():
                while True:
                    yield await arriving.get()

            client.messages = messages()
            return client

        async def __aexit__(self, *exc):
            return False

    async def handle(broker_id, topic, payload):
        handled.append(topic)

    async def allowed(host, port):
        pass

    async def settle():
        for _ in range(10):
            await asyncio.sleep(0)

    async def go():
        nonlocal arriving
        arriving = asyncio.Queue()
        task = asyncio.create_task(
            subscriber._subscribe("b1", {"url": "mqtt://broker.example:1883"})
        )
        await settle()
        assert client.calls == [("+", "lab/temp")]
        subscriber._wanted = {"b1": {"lab/flow"}}
        subscriber._changed["b1"].set()
        await settle()
        assert client.calls[1:] == [("-", "lab/temp"), ("+", "lab/flow")]
        arriving.put_nowait(Message("lab/temp"))
        arriving.put_nowait(Message("lab/flow"))
        await settle()
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        assert len(asyncio.all_tasks()) == 1  # the follower stopped too

    monkeypatch.setattr(subscriber.aiomqtt, "Client", Connection)
    monkeypatch.setattr(subscriber, "check_broker_host", allowed)
    monkeypatch.setattr(subscriber, "_handle_message", handle)
    redis = Redis()
    monkeypatch.setattr(subscriber, "get_redis", lambda: redis)
    monkeypatch.setattr(subscriber, "_running", True)
    monkeypatch.setattr(subscriber, "_wanted", {"b1": {"lab/temp"}})
    run(go())
    assert handled == ["lab/flow"]


# --- the state the admin page shows (#71) --------------------------------------


class ClockRedis(Redis):
    """Redis whose keys expire, on a clock the test moves."""

    def __init__(self):
        super().__init__()
        self.now, self.expires = 0.0, {}

    async def get(self, key):
        if self.expires.get(key, float("inf")) <= self.now:
            self.values.pop(key, None)
        return self.values.get(key)

    async def set(self, key, value, ex=None):
        self.values[key] = value
        self.expires[key] = self.now + ex if ex else float("inf")


def connection(lost=False):
    """A stand-in aiomqtt.Client whose broker sends nothing, or drops the
    connection as soon as it opens."""

    class Connection(Client):
        def __init__(self, **kwargs):
            super().__init__()

        async def __aenter__(self):
            async def messages():
                if lost:
                    raise aiomqtt.MqttError("connection lost")
                await asyncio.Event().wait()
                yield

            self.messages = messages()
            return self

        async def __aexit__(self, *exc):
            return False

    return Connection


def bridge(monkeypatch, lost=False):
    redis = ClockRedis()

    async def allowed(host, port):
        pass

    monkeypatch.setattr(subscriber.aiomqtt, "Client", connection(lost))
    monkeypatch.setattr(subscriber, "check_broker_host", allowed)
    monkeypatch.setattr(subscriber, "get_db", one_topic)
    monkeypatch.setattr(subscriber, "get_redis", lambda: redis)
    monkeypatch.setattr(subscriber, "_running", True)
    return redis


async def settle():
    for _ in range(10):
        await asyncio.sleep(0)


async def supervise(redis, seconds):
    """What the supervisor does, every SUPERVISE_EVERY seconds for `seconds`;
    returns the states seen after each round."""
    seen = []
    for _ in range(seconds // subscriber.SUPERVISE_EVERY):
        redis.now += subscriber.SUPERVISE_EVERY
        await subscriber._reconcile()
        await settle()
        seen.append(await redis.get("mqtt:bridge:b1:state"))
    return seen


def test_a_quiet_broker_stays_connected(monkeypatch):
    """#71: no messages for well over CONNECTED_TTL, and the broker still shows
    as connected; it showed DISCONNECTED once 120 s passed without one."""
    redis = bridge(monkeypatch)

    async def go():
        task = asyncio.create_task(
            subscriber._subscribe("b1", {"url": "mqtt://broker.example:1883"})
        )
        subscriber._tasks["b1"] = task
        await settle()
        seen = await supervise(redis, 3 * subscriber.CONNECTED_TTL)
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        return seen

    seen = run(go())
    assert set(seen) == {"connected"}
    assert redis.values["mqtt:bridge:b1:state"] == "disconnected"
    assert subscriber._connected == set()


def test_a_lost_connection_is_not_shown_as_connected(monkeypatch):
    redis = bridge(monkeypatch, lost=True)

    async def go():
        broker = {"url": "mqtt://broker.example:1883", "reconnect_delay_ms": 10**9}
        task = asyncio.create_task(subscriber._subscribe("b1", broker))
        subscriber._tasks["b1"] = task
        await settle()
        seen = await supervise(redis, 2 * subscriber.CONNECTED_TTL)
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        return seen

    seen = run(go())
    assert "connected" not in seen
    assert (
        seen[0] == "reconnecting" and seen[-1] is None
    )  # the API reports a missing state as disconnected
    assert subscriber._connected == set()
