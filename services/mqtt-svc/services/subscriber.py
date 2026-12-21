"""aiomqtt subscriber (ADR-0012).

For each active external broker in the database, keeps one subscription to all
topics (#). Each message is:
  1. cached as the latest value: mqtt:latest:{broker_id}:{topic} (1 hour);
  2. published on mqtt:{broker_id}:{topic}, which tutorial-svc's /ws/mqtt
     fans out to browsers;
  3. added to the admin page's tail and counters.

Only one process subscribes, whatever the number of uvicorn workers: they elect
a leader through a Redis key that the leader renews every few seconds. Before,
every worker subscribed, so each message arrived once per worker; a duplicate
check hid that, but also dropped a sensor's repeated identical readings
(TAD RISK-15). If the leader dies, another worker takes over within
LEADER_TTL seconds.
"""
import asyncio
import json
import logging
import uuid
from datetime import datetime, timezone

import aiomqtt
from db.mongodb import get_db
from db.redis import get_redis
from services.broker_address import BrokerAddressError, check_broker_host
from services.broker_url import connection_args
from services.crypto import decrypt

log = logging.getLogger(__name__)

LEADER_KEY = "mqtt:subscriber:leader"
LEADER_TTL = 30          # seconds
SUPERVISE_EVERY = 10     # seconds

# Renew the key only if this process still holds it.
_RENEW = """
if redis.call('get', KEYS[1]) == ARGV[1] then
  return redis.call('expire', KEYS[1], ARGV[2])
end
return 0
"""
_RELEASE = """
if redis.call('get', KEYS[1]) == ARGV[1] then
  return redis.call('del', KEYS[1])
end
return 0
"""

_instance = uuid.uuid4().hex
_tasks: dict[str, asyncio.Task] = {}   # broker_id → running task
_supervisor_task: asyncio.Task | None = None
_running = False


async def start():
    global _running, _supervisor_task
    _running = True
    _supervisor_task = asyncio.create_task(_supervisor())


async def stop():
    global _running
    _running = False
    if _supervisor_task:
        _supervisor_task.cancel()
    _stop_all()
    try:
        await get_redis().eval(_RELEASE, 1, LEADER_KEY, _instance)
    except Exception:
        pass


def _stop_all():
    for task in _tasks.values():
        task.cancel()
    _tasks.clear()


async def _is_leader() -> bool:
    redis = get_redis()
    if await redis.set(LEADER_KEY, _instance, nx=True, ex=LEADER_TTL):
        log.info("MQTT subscriber: this worker is now the leader")
        return True
    return bool(await redis.eval(_RENEW, 1, LEADER_KEY, _instance, LEADER_TTL))


async def _supervisor():
    """Hold or wait for leadership; the leader reconciles subscriptions with the database."""
    while _running:
        try:
            if await _is_leader():
                await _reconcile()
            elif _tasks:
                log.info("MQTT subscriber: lost leadership, stopping subscriptions")
                _stop_all()
        except Exception as exc:
            log.warning("Supervisor error: %s", exc)
        await asyncio.sleep(SUPERVISE_EVERY)


async def _reconcile():
    db = get_db()
    brokers = await db.mqtt_brokers.find({"active": True, "type": "external"}).to_list(100)
    active_ids = {str(b["_id"]) for b in brokers}

    # Stop tasks for removed/deactivated brokers
    for bid in list(_tasks.keys()):
        if bid not in active_ids:
            _tasks[bid].cancel()
            del _tasks[bid]

    # Start tasks for new brokers
    for broker in brokers:
        bid = str(broker["_id"])
        if bid not in _tasks or _tasks[bid].done():
            _tasks[bid] = asyncio.create_task(_subscribe(bid, broker))


async def _subscribe(broker_id: str, broker: dict):
    """Subscribe to all topics on a single broker and publish to Redis."""
    try:
        target = connection_args(broker["url"])
    except ValueError as exc:
        log.warning("MQTT broker %s has an invalid URL: %s", broker_id, exc)
        await get_redis().set(f"mqtt:bridge:{broker_id}:state", "invalid_url", ex=300)
        return
    username = broker.get("username")
    password = decrypt(broker["password_encrypted"]) if broker.get("password_encrypted") else None
    reconnect_delay = broker.get("reconnect_delay_ms", 3000) / 1000

    while _running:
        # Before every connection: what the name resolves to can change (SC-11).
        try:
            await check_broker_host(target["hostname"], target["port"])
        except BrokerAddressError as exc:
            log.warning("MQTT broker %s refused: %s", broker_id, exc)
            try:
                await get_redis().set(f"mqtt:bridge:{broker_id}:state", "refused_address", ex=300)
            except Exception:
                pass
            await asyncio.sleep(max(reconnect_delay, 60))
            continue
        try:
            async with aiomqtt.Client(
                **target,
                username=username,
                password=password,
                timeout=10,
            ) as client:
                log.info("MQTT connected: broker=%s %s:%s tls=%s", broker_id,
                         target["hostname"], target["port"], "tls_context" in target)
                redis = get_redis()
                await redis.set(f"mqtt:bridge:{broker_id}:state", "connected", ex=120)
                await client.subscribe("#", qos=broker.get("qos_default", 1))
                async for message in client.messages:
                    await redis.set(f"mqtt:bridge:{broker_id}:state", "connected", ex=120)
                    await _handle_message(broker_id, str(message.topic), message.payload)
        except asyncio.CancelledError:
            try:
                await get_redis().set(f"mqtt:bridge:{broker_id}:state", "disconnected", ex=300)
            except Exception:
                pass
            return
        except Exception as exc:
            log.warning("MQTT broker %s error: %s — reconnecting in %.1fs", broker_id, exc, reconnect_delay)
            try:
                await get_redis().set(f"mqtt:bridge:{broker_id}:state", "reconnecting", ex=120)
            except Exception:
                pass
            await asyncio.sleep(reconnect_delay)


async def _handle_message(broker_id: str, topic: str, payload: bytes):
    redis = get_redis()
    value = payload.decode("utf-8", errors="replace") if isinstance(payload, (bytes, bytearray)) else str(payload)

    # Cache latest value
    await redis.set(f"mqtt:latest:{broker_id}:{topic}", value, ex=3600)

    now = datetime.now(timezone.utc)
    envelope = json.dumps({
        "broker_id": broker_id,
        "topic": topic,
        "value": value,
        "ts": now.isoformat(),
    })

    # Publish to pub/sub channel for WebSocket fan-out
    await redis.publish(f"mqtt:{broker_id}:{topic}", envelope)

    # Append to global payload tail (capped at 200 entries)
    await redis.lpush("mqtt:tail", envelope)
    await redis.ltrim("mqtt:tail", 0, 199)

    # Increment per-bridge topic and throughput counters
    await redis.incr(f"mqtt:bridge:{broker_id}:topics")
    await redis.incr(f"mqtt:bridge:{broker_id}:throughput_pm")
    await redis.expire(f"mqtt:bridge:{broker_id}:topics", 86400)
    await redis.expire(f"mqtt:bridge:{broker_id}:throughput_pm", 60)
