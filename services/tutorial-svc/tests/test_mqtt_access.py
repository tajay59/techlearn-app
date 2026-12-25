"""Live MQTT values for readers (Security model SD-2): readers who aren't signed
in, and students, get only the broker and topic pairs published tutorials use;
authors, editors and admins, with a ticket, any topic."""

import asyncio
import json
from datetime import UTC, datetime
from typing import Any

import pytest
from bson import ObjectId

import websockets.mqtt_ws as ws
from routers.tutorials import invalidate_published_cache
from techlearn_common import live_topics
from utils import mqtt_access
from utils.mqtt_access import is_public, pair, tree_pairs


def run(coro):
    return asyncio.run(coro)


# --- which pairs a page tree reads -------------------------------------------


def test_every_live_block_shape_is_read():
    layout = [
        {"type": "mqtt_value", "props": {"brokerId": "b1", "topic": "lab/temp"}},
        {"type": "mqtt_gauge", "props": {"broker_id": "b1", "topic": "lab/humidity"}},
        {
            "type": "mqtt_chart",
            "props": {
                "brokerId": "b2",
                "topic": "plant/flow",
                "topics": [{"topic": "plant/pressure", "color": "#ff0000"}],
            },
        },
        {
            "type": "tabs",
            "props": {},
            "children": [
                {
                    "type": "sensor_feed",
                    "props": {"broker_id": "b3", "topics": ["a/1", "a/2"]},
                },
            ],
        },
    ]
    assert tree_pairs(layout) == {
        pair("b1", "lab/temp"),
        pair("b1", "lab/humidity"),
        pair("b2", "plant/flow"),
        pair("b2", "plant/pressure"),
        pair("b3", "a/1"),
        pair("b3", "a/2"),
    }


def test_incomplete_and_other_blocks_read_nothing():
    layout = [
        {"type": "mqtt_value", "props": {"topic": "no/broker"}},
        {"type": "mqtt_gauge", "props": {"brokerId": "b1"}},
        {
            "type": "mqtt_chart",
            "props": {"brokerId": "b1", "topics": [{"color": "#000000"}, 5, None]},
        },
        {"type": "paragraph", "props": {"brokerId": "b1", "topic": "not/live"}},
        "not a block",
    ]
    assert tree_pairs(layout) == set()


# --- the published set, cached ----------------------------------------------

PUBLISHED = ObjectId()
DRAFT_ONLY = ObjectId()


class Cursor:
    def __init__(self, docs):
        self.docs = docs

    async def to_list(self, length=None):
        return self.docs

    def __aiter__(self):
        async def gen():
            for d in self.docs:
                yield d

        return gen()


class Db:
    def __init__(self):
        self.reads = 0
        live = {"type": "mqtt_value", "props": {"brokerId": "b1", "topic": "lab/temp"}}
        draft = {
            "type": "mqtt_value",
            "props": {"brokerId": "b1", "topic": "lab/secret"},
        }
        self.versions_by_id = {
            PUBLISHED: {"_id": PUBLISHED, "page_tree": {"layout": [live]}},
            DRAFT_ONLY: {"_id": DRAFT_ONLY, "page_tree": {"layout": [draft]}},
        }
        db = self

        class Tutorials:
            def find(self, query, projection):
                db.reads += 1
                assert query["status"] == "published"
                return Cursor([{"_id": ObjectId(), "published_version_id": PUBLISHED}])

        class Versions:
            def find(self, query, projection):
                return Cursor([db.versions_by_id[i] for i in query["_id"]["$in"]])

        self.tutorials, self.versions = Tutorials(), Versions()


class Cache:
    def __init__(self, broken=False):
        self.sets, self.broken = {}, broken

    async def exists(self, key):
        if self.broken:
            raise ConnectionError("cache down")
        return int(key in self.sets)

    async def sismember(self, key, member):
        return member in self.sets.get(key, set())

    def pipeline(self):
        cache, ops = self, []

        class Pipe:
            def delete(self, key):
                ops.append(("delete", key))

            def sadd(self, key, *members):
                ops.append(("sadd", key, members))

            def expire(self, key, seconds):
                assert seconds == mqtt_access.CACHE_TTL

            async def execute(self):
                for op in ops:
                    if op[0] == "delete":
                        cache.sets.pop(op[1], None)
                    else:
                        cache.sets.setdefault(op[1], set()).update(op[2])

        return Pipe()

    async def scan_iter(self, match=None, count=None):
        for key in []:
            yield key

    async def delete(self, *keys):
        for key in keys:
            self.sets.pop(key, None)


def test_published_pairs_are_public_and_drafts_are_not():
    db, cache = Db(), Cache()
    assert run(is_public(cache, db, "b1", "lab/temp"))
    assert not run(is_public(cache, db, "b1", "lab/secret"))
    assert not run(is_public(cache, db, "b2", "lab/temp"))
    assert db.reads == 1  # built once, then read from the cache


def test_an_empty_published_set_is_still_cached():
    db, cache = Db(), Cache()
    db.versions_by_id[PUBLISHED]["page_tree"]["layout"] = []
    assert not run(is_public(cache, db, "b1", "lab/temp"))
    assert not run(is_public(cache, db, "b1", "lab/temp"))
    assert db.reads == 1


def test_publishing_changes_clear_the_set():
    db = Db()
    cache: Any = Cache()
    run(is_public(cache, db, "b1", "lab/temp"))
    run(invalidate_published_cache(cache))
    assert mqtt_access.PUBLIC_KEY not in cache.sets
    run(is_public(cache, db, "b1", "lab/temp"))
    assert db.reads == 2


def test_without_the_cache_the_database_answers():
    db = Db()
    assert run(is_public(Cache(broken=True), db, "b1", "lab/temp"))
    assert not run(is_public(Cache(broken=True), db, "b1", "lab/secret"))


# --- the socket's check -----------------------------------------------------------


class Tickets:
    def __init__(self, **tickets):
        self.data = {
            f"ws_ticket:{t}": json.dumps({"user_id": "u", "role": r})
            for t, r in tickets.items()
        }

    async def getdel(self, key):
        return self.data.pop(key, None)


@pytest.fixture
def socket_env(monkeypatch):
    tickets = Tickets(a="author", e="editor", d="admin", s="student")
    db, cache = Db(), Cache()
    monkeypatch.setattr(ws, "get_redis", lambda: tickets)
    monkeypatch.setattr(ws, "get_cache", lambda: cache)
    monkeypatch.setattr(ws, "get_db", lambda: db)
    return tickets


def may_read(broker, topic, ticket):
    claims = run(ws._redeem(ticket)) if ticket else None
    return run(ws._may_read(broker, topic, claims))


@pytest.mark.parametrize("ticket", [None, "s"])
def test_anonymous_and_students_read_only_published_topics(socket_env, ticket):
    assert may_read("b1", "lab/temp", ticket)
    assert not may_read("b1", "lab/secret", "s" if ticket else None)


@pytest.mark.parametrize("ticket", ["a", "e", "d"])
def test_authors_editors_and_admins_read_any_topic(socket_env, ticket):
    assert may_read("b9", "any/topic", ticket)


def test_a_ticket_works_once(socket_env):
    assert may_read("b9", "any/topic", "a")
    assert run(ws._redeem("a")) is None


def test_a_bad_ticket_is_refused_not_read_as_anonymous(socket_env):
    class Browser:
        headers, code = {}, None

        async def accept(self):
            pass

        async def close(self, code):
            self.code = code

    browser: Any = Browser()
    run(ws.mqtt_ws(browser, "b1", "lab/temp", "made-up"))  # a topic anyone may read
    assert browser.code == 4003


@pytest.mark.parametrize(
    ("value", "left", "age"),
    [("21.5", 3000, 600), ("21.5", -1, None), (None, -2, None)],
)
def test_the_cached_value_says_when_it_came(monkeypatch, value, left, age):
    class Pipe:
        def get(self, key):
            assert key == "mqtt:latest:b1:lab/temp"
            return self

        ttl = get

        async def execute(self):
            return [value, left]

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            pass

    class Latest:
        pipeline = Pipe

    monkeypatch.setattr(ws, "get_cache", Latest)
    first = run(ws._latest("b1", "lab/temp"))
    if value is None:
        assert first is None
        return
    message = json.loads(first or "")
    assert (message["value"], message["cached"]) == (value, True)
    if age is None:
        assert message["ts"] is None
    else:
        came = datetime.fromisoformat(message["ts"])
        assert abs((datetime.now(UTC) - came).total_seconds() - age) < 5


# --- what mqtt-svc is told (techlearn_common.live_topics) ---------------------------


class TopicsCache:
    def __init__(self):
        self.rev, self.requested = 0, {}

    async def incr(self, key):
        assert key == live_topics.REV_KEY
        self.rev += 1

    async def zadd(self, key, members):
        assert key == live_topics.REQUESTED_KEY
        new = len(set(members) - set(self.requested))
        self.requested.update(members)
        return new


def test_an_authors_topic_is_requested_and_a_readers_is_not(socket_env, monkeypatch):
    cache = TopicsCache()
    monkeypatch.setattr(ws, "get_cache", lambda: cache)
    assert may_read("b9", "typed/in/builder", "a")
    assert set(cache.requested) == {pair("b9", "typed/in/builder")}
    assert not may_read("b9", "anything", None)
    assert not may_read("b9", "anything", "s")
    assert set(cache.requested) == {pair("b9", "typed/in/builder")}


def test_mqtt_svc_is_told_once_per_new_topic_and_never_of_wildcards():
    cache = TopicsCache()
    for topic in ("a", "a", "b", "#", "lab/+"):
        run(mqtt_access.record_request(cache, "b1", topic))
    assert set(cache.requested) == {pair("b1", "a"), pair("b1", "b")}
    assert cache.rev == 2


def test_telling_mqtt_svc_never_fails_the_request():
    cache: Any = None  # not connected yet
    run(mqtt_access.topics_changed(cache))
    run(mqtt_access.record_request(cache, "b1", "a"))
