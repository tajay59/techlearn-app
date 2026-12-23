"""WebSockets close when the sign-in session that opened them ends (ADR-0030)."""

import asyncio
import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any

import pytest

import kafka.consumer as consumer
import websockets.hub as hub
from routers import notifications
from routers.notifications import create_ws_ticket


class Socket:
    """A browser that stays connected until the server closes it."""

    def __init__(self):
        self.code, self.sent, self.gone = None, [], asyncio.Event()

    async def receive_text(self):
        await self.gone.wait()
        raise RuntimeError("disconnected")

    async def send_text(self, data):
        self.sent.append(data)

    async def close(self, code):
        self.code = code


class Bus:
    """The cache Redis: delivers a published message to the hub at once."""

    async def subscribe(self, channel):
        pass

    unsubscribe = subscribe

    async def publish(self, channel, data):
        hub._deliver(channel, data)


class Sessions:
    def __init__(self):
        later = (datetime.now(UTC) + timedelta(days=1)).replace(
            tzinfo=None
        )  # as PyMongo returns it
        self.docs = {
            sid: {"_id": sid, "ended_at": None, "expires_at": later}
            for sid in ("s1", "s2")
        }

    async def find_one(self, filter, projection=None):
        doc = self.docs.get(filter["_id"])
        return doc if doc and doc["ended_at"] is None else None


@pytest.fixture
def sessions(monkeypatch):
    bus, sessions = Bus(), Sessions()
    monkeypatch.setattr(hub, "_pubsub", bus)
    monkeypatch.setattr(hub, "_lock", asyncio.Lock())
    monkeypatch.setattr(hub, "get_cache", lambda: bus)
    monkeypatch.setattr(hub, "get_db", lambda: SimpleNamespace(sessions=sessions))
    hub._channels.clear()
    return sessions


async def open_socket(session_id="s1", user="u1"):
    ws: Any = Socket()
    ticket = (
        {"user_id": user, "role": "author", "session_id": session_id}
        if session_id
        else None
    )
    task = asyncio.create_task(hub.serve(ws, ["news"], ticket=ticket))
    await asyncio.sleep(0.01)
    return ws, task


async def finish(*sockets):
    for ws, task in sockets:
        ws.gone.set()
        await asyncio.wait_for(task, 1)


@pytest.mark.parametrize(
    "ended, codes", [("s1", [4401, None, None]), (None, [4401, 4401, None])]
)
def test_the_event_closes_the_sockets_of_the_session_or_of_the_person(
    sessions, ended, codes
):
    async def run():
        sockets = [
            await open_socket("s1"),
            await open_socket("s2"),
            await open_socket("s2", user="u2"),
        ]
        await consumer._dispatch(
            "session.ended", {"user_id": "u1", "session_id": ended, "reason": "x"}
        )
        await asyncio.sleep(0.01)
        assert [ws.code for ws, _ in sockets] == codes
        await hub.get_cache().publish("news", "hello")
        await asyncio.sleep(0.01)
        assert [ws.sent for ws, _ in sockets] == [[] if c else ["hello"] for c in codes]
        await finish(*sockets)
        assert not hub._channels

    asyncio.run(run())


def test_the_event_is_never_sent_to_the_browser(sessions):
    async def run():
        socket = await open_socket("s1")
        await hub.close_sessions("u1", "another-session")
        await asyncio.sleep(0.01)
        assert (socket[0].code, socket[0].sent) == (None, [])
        await finish(socket)

    asyncio.run(run())


@pytest.mark.parametrize("case", ["ended", "expired", "unknown", "no-session"])
def test_a_ticket_of_an_ended_session_opens_nothing(sessions, case):
    # An access token outlives its session by minutes and can still get a ticket.
    if case == "ended":
        sessions.docs["s1"]["ended_at"] = datetime.now(UTC)
    if case == "expired":
        sessions.docs["s1"]["expires_at"] = datetime.now(UTC) - timedelta(seconds=1)

    async def run():
        ws, task = Socket(), None
        ticket = {
            "user_id": "u1",
            "role": "author",
            "session_id": {"unknown": "s9", "no-session": None}.get(case, "s1"),
        }
        task = asyncio.create_task(
            hub.serve(ws, ["news"], first="secret", ticket=ticket)
        )
        await asyncio.wait_for(task, 1)
        assert (ws.code, ws.sent) == (4401, [])
        assert not hub._channels

    asyncio.run(run())


def test_a_socket_closes_when_the_sessions_30_days_are_over(sessions):
    sessions.docs["s1"]["expires_at"] = datetime.now(UTC) + timedelta(milliseconds=50)

    async def run():
        ws, task = await open_socket("s1")
        await asyncio.wait_for(task, 1)
        assert ws.code == 4401

    asyncio.run(run())


def test_an_anonymous_reader_needs_no_session(sessions):
    async def run():
        socket = await open_socket(None)
        await hub.close_sessions("u1", None)
        await hub.get_cache().publish("news", "hello")
        await asyncio.sleep(0.01)
        assert (socket[0].code, socket[0].sent) == (None, ["hello"])
        await finish(socket)

    asyncio.run(run())


def test_the_ticket_names_the_session():
    stored = {}

    class Redis:
        async def set(self, key, value, ex):
            stored[key] = (json.loads(value), ex)

    answer = asyncio.run(
        create_ws_ticket(
            claims={"sub": "u1", "role": "author", "sid": "s1"}, redis=Redis()
        )
    )
    assert stored == {
        f"{notifications.WS_TICKET_PREFIX}{answer['ticket']}": (
            {"user_id": "u1", "role": "author", "session_id": "s1"},
            30,
        )
    }
