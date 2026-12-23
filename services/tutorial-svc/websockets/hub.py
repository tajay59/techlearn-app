"""WebSocket fan-out through Redis pub/sub (ADR-0011).

Each worker keeps one Redis subscription, shared by every socket it serves,
instead of one Redis connection per open socket (TAD RISK-16). A socket
registers the channels it wants: the first socket on a channel subscribes to
it, the last one to leave unsubscribes. Messages are queued per socket, so one
slow browser can't hold up the others; when a queue is full the oldest message
is dropped (live values move on anyway).

Channels, all on the cache Redis:
    notifications:{user_id}      one user
    notifications:role:{role}    every signed-in user with that role
    mqtt:{broker_id}:{topic}     live values published by mqtt-svc
    sessions:ended:{user_id}     not for browsers: closes that person's sockets

A socket opened with a ticket belongs to a sign-in session. When the session
ends (ADR-0030), the Kafka event session.ended reaches one worker, which
publishes on the last channel; every worker then closes the sockets it holds,
with code 4401. A socket opened after that is refused the same way: an access
token outlives its session by up to 15 minutes and could still get a ticket.
"""

import asyncio
import json
from collections import defaultdict
from datetime import UTC, datetime

import structlog
from fastapi import WebSocket

from config import settings
from db.mongodb import get_db
from db.redis import get_cache

log = structlog.get_logger()

QUEUE_SIZE = 100
SESSION_ENDED_CODE = 4401
_ENDED_PREFIX = "sessions:ended:"
_KEEPALIVE_CHANNEL = "ws:hub:keepalive"  # keeps the subscription open when no socket is


class _Socket:
    def __init__(self, ws: WebSocket, session_id: str | None = None):
        self.ws = ws
        self.session_id = session_id
        self.ended = asyncio.Event()
        self.queue: asyncio.Queue[str] = asyncio.Queue(maxsize=QUEUE_SIZE)

    def offer(self, data: str) -> None:
        if self.queue.full():
            try:
                self.queue.get_nowait()
            except asyncio.QueueEmpty:
                pass
        self.queue.put_nowait(data)


_channels: dict[str, set[_Socket]] = defaultdict(set)
_pubsub = None
_reader: asyncio.Task | None = None
_lock = asyncio.Lock()


async def start() -> None:
    global _pubsub, _reader
    _pubsub = get_cache().pubsub(ignore_subscribe_messages=True)
    await _pubsub.subscribe(_KEEPALIVE_CHANNEL)
    _reader = asyncio.create_task(_read())


async def stop() -> None:
    if _reader:
        _reader.cancel()
    if _pubsub:
        await _pubsub.aclose()


async def _read() -> None:
    while True:
        try:
            message = await _pubsub.get_message(timeout=1.0)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            # redis-py reconnects and re-subscribes on the next read.
            log.warning("ws_hub_read_error", error=str(exc))
            await asyncio.sleep(1)
            continue
        if not message or message.get("type") != "message":
            continue
        _deliver(message["channel"], message["data"])


def _deliver(channel: str, data: str) -> None:
    socks = list(_channels.get(channel, ()))
    if channel.startswith(_ENDED_PREFIX):
        ended = json.loads(data)["session_id"]  # None: all of the person's sessions
        for sock in socks:
            if ended is None or sock.session_id == ended:
                sock.ended.set()
        return
    for sock in socks:
        sock.offer(data)


async def _register(channels: list[str], sock: _Socket) -> None:
    async with _lock:
        for channel in channels:
            if not _channels[channel]:
                await _pubsub.subscribe(channel)
            _channels[channel].add(sock)


async def _unregister(channels: list[str], sock: _Socket) -> None:
    async with _lock:
        for channel in channels:
            socks = _channels.get(channel)
            if socks is None:
                continue
            socks.discard(sock)
            if not socks:
                del _channels[channel]
                try:
                    await _pubsub.unsubscribe(channel)
                except Exception:
                    pass


async def _session_seconds_left(session_id: str | None) -> float:
    """How long the session may still last; 0 when it has ended."""
    session = await get_db().sessions.find_one(
        {"_id": session_id, "ended_at": None}, {"expires_at": 1}
    )
    if not session:
        return 0
    expires_at = session["expires_at"]
    if expires_at.tzinfo is None:  # PyMongo returns naive datetimes in UTC
        expires_at = expires_at.replace(tzinfo=UTC)
    return max(0, (expires_at - datetime.now(UTC)).total_seconds())


async def serve(
    ws: WebSocket,
    channels: list[str],
    first: str | None = None,
    ticket: dict | None = None,
) -> None:
    """Stream the channels' messages to an accepted socket until it closes, or
    until the session of the ticket that opened it ends."""
    sock = _Socket(ws, (ticket or {}).get("session_id"))
    if ticket:
        channels = [*channels, f"{_ENDED_PREFIX}{ticket['user_id']}"]
    await _register(channels, sock)
    seconds_left = None
    if ticket:
        # After registering: a session that ends from here on is announced on
        # the channel, so nothing falls between the check and the listening.
        try:
            seconds_left = await _session_seconds_left(sock.session_id)
        except Exception as exc:
            log.warning("ws_hub_session_check_failed", error=str(exc))
            seconds_left = 0
        if not seconds_left:
            await _unregister(channels, sock)
            await ws.close(code=SESSION_ENDED_CODE)
            return
    if first:
        sock.offer(first)

    async def _pump() -> None:
        while True:
            await ws.send_text(await sock.queue.get())

    async def _receive() -> None:
        while True:
            await ws.receive_text()  # clients send nothing; this ends when they close

    pump = asyncio.create_task(_pump())
    waits = [asyncio.create_task(_receive()), asyncio.create_task(sock.ended.wait())]
    try:
        done, _ = await asyncio.wait(
            waits, timeout=seconds_left, return_when=asyncio.FIRST_COMPLETED
        )
        if sock.ended.is_set() or not done:  # ended, or its 30 days are over
            pump.cancel()
            await ws.close(code=SESSION_ENDED_CODE)
    except Exception:
        pass
    finally:
        for task in (pump, *waits):
            task.cancel()
        # Their errors (the browser went away) are the normal end.
        await asyncio.gather(pump, *waits, return_exceptions=True)
        await _unregister(channels, sock)


def origin_allowed(ws: WebSocket) -> bool:
    origin = ws.headers.get("origin", "")
    if not origin:
        return True  # not a browser (scripts, tests); browsers always send Origin
    allowed = {o.strip() for o in settings.ws_allowed_origins.split(",") if o.strip()}
    return origin in allowed


async def send_to_user(user_id: str, payload: dict) -> None:
    await get_cache().publish(f"notifications:{user_id}", json.dumps(payload))


async def send_to_role(role: str, payload: dict) -> None:
    await get_cache().publish(f"notifications:role:{role}", json.dumps(payload))


async def close_sessions(user_id: str, session_id: str | None) -> None:
    """Close the sockets of one ended session, or of all of a person's sessions."""
    await get_cache().publish(
        f"{_ENDED_PREFIX}{user_id}", json.dumps({"session_id": session_id})
    )
