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
"""
import asyncio
import json
import logging
from collections import defaultdict

from fastapi import WebSocket

from config import settings
from db.redis import get_cache

log = logging.getLogger(__name__)

QUEUE_SIZE = 100
_KEEPALIVE_CHANNEL = "ws:hub:keepalive"   # keeps the subscription open when no socket is


class _Socket:
    def __init__(self, ws: WebSocket):
        self.ws = ws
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
            log.warning("ws_hub_read_error: %s", exc)
            await asyncio.sleep(1)
            continue
        if not message or message.get("type") != "message":
            continue
        for sock in list(_channels.get(message["channel"], ())):
            sock.offer(message["data"])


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


async def serve(ws: WebSocket, channels: list[str], first: str | None = None) -> None:
    """Stream the channels' messages to an accepted socket until it closes."""
    sock = _Socket(ws)
    await _register(channels, sock)
    if first:
        sock.offer(first)

    async def _pump() -> None:
        while True:
            await ws.send_text(await sock.queue.get())

    pump = asyncio.create_task(_pump())
    try:
        while True:
            await ws.receive_text()   # clients send nothing; this ends when they close
    except Exception:
        pass
    finally:
        pump.cancel()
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
