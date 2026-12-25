"""aiomqtt subscriber (ADR-0012).

For each active external broker in the database, subscribes to the topics in use
(Security model SD-2), never to every topic (`#`). In use are the topics of the
live blocks in every tutorial that isn't archived (the version readers see, the
latest save, and the versions under review or approved), and the topics an
author, editor or admin opened in the last few hours, as the builder does before
a save (techlearn_common.live_topics). The list is built again when tutorial-svc
says it may have changed, and every REFRESH_EVERY seconds. When it can't be
built, the subscriptions stay as they are.

Each message is:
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
import time
import uuid
from datetime import UTC, datetime

import aiomqtt
import structlog

from db.mongodb import get_db
from db.redis import get_redis
from services.broker_address import BrokerAddressError, check_broker_host
from services.broker_url import connection_args
from services.crypto import decrypt
from techlearn_common import live_topics

log = structlog.get_logger()

LEADER_KEY = "mqtt:subscriber:leader"
LEADER_TTL = 30  # seconds
SUPERVISE_EVERY = 10  # seconds
REFRESH_EVERY = (
    300  # seconds: rebuild the topics in use even if nothing said they changed
)
RETRY_EVERY = 60  # seconds: ask again for a topic the broker refused
CONNECTED_TTL = 120  # seconds: "connected" lapses this long after the last refresh
MAX_REQUESTED = 500  # of the pairs authors opened, the most recent ones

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
_tasks: dict[str, asyncio.Task] = {}  # broker_id → running task
_supervisor_task: asyncio.Task | None = None
_running = False

# broker_id → topics in use. None until the first build succeeds: unknown is
# not the same as none.
_wanted: dict[str, set[str]] | None = None
_rev_seen: str | None = None
_built_at = 0.0
_changed: dict[str, asyncio.Event] = {}  # broker_id → set when the topics in use change
# Brokers with an open connection. The supervisor refreshes their "connected"
# state every SUPERVISE_EVERY seconds, so a broker whose sensors are quiet
# still shows as connected (#71); messages no longer have to keep it alive.
_connected: set[str] = set()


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
    _changed.clear()
    _connected.clear()


async def _is_leader() -> bool:
    redis = get_redis()
    if await redis.set(LEADER_KEY, _instance, nx=True, ex=LEADER_TTL):
        log.info("mqtt_leader_gained")
        return True
    return bool(await redis.eval(_RENEW, 1, LEADER_KEY, _instance, LEADER_TTL))


async def _supervisor():
    """Hold or wait for leadership; the leader reconciles subscriptions with the database."""
    while _running:
        try:
            if await _is_leader():
                await _reconcile()
            elif _tasks:
                log.info("mqtt_leader_lost")
                _stop_all()
        except Exception as exc:
            log.warning("mqtt_supervisor_error", error=str(exc))
        await asyncio.sleep(SUPERVISE_EVERY)


async def topics_in_use(db, redis) -> dict[str, set[str]]:
    """The topics to subscribe to, per broker. Raises if MongoDB or Redis can't
    be read; the caller then keeps what it has."""
    tutorials = await db.tutorials.find(
        {"status": {"$ne": "archived"}},
        {
            "status": 1,
            "published_version_id": 1,
            "workflow.review_version_id": 1,
            "workflow.approved_version_id": 1,
        },
    ).to_list(length=None)
    known = {t["_id"] for t in tutorials}
    ids = set()
    for t in tutorials:
        workflow = t.get("workflow") or {}
        ids |= {workflow.get("review_version_id"), workflow.get("approved_version_id")}
        if t.get("status") == "published":
            ids.add(t.get("published_version_id"))
    # The latest save of each tutorial, from the index on (tutorial_id, version_number).
    async for row in await db.versions.aggregate(
        [
            {"$sort": {"tutorial_id": 1, "version_number": -1}},
            {"$group": {"_id": "$tutorial_id", "latest": {"$first": "$_id"}}},
        ]
    ):
        if row["_id"] in known:
            ids.add(row["latest"])
    ids.discard(None)

    pairs: set[str] = set()
    if ids:
        async for version in db.versions.find(
            {"_id": {"$in": list(ids)}}, {"page_tree.layout": 1}
        ):
            pairs |= live_topics.tree_pairs(
                (version.get("page_tree") or {}).get("layout") or []
            )

    oldest = int(time.time()) - live_topics.REQUESTED_TTL
    await redis.zremrangebyscore(live_topics.REQUESTED_KEY, "-inf", oldest)
    pairs |= set(await redis.zrevrange(live_topics.REQUESTED_KEY, 0, MAX_REQUESTED - 1))

    wanted: dict[str, set[str]] = {}
    for value in pairs:
        found = live_topics.split(value)
        if found and live_topics.subscribable(found[1]):
            wanted.setdefault(found[0], set()).add(found[1])
    return wanted


async def _refresh_topics(db, redis) -> None:
    """Rebuild the topics in use if tutorial-svc raised the counter, or after
    REFRESH_EVERY seconds. On an error the subscriptions stay as they are."""
    global _wanted, _rev_seen, _built_at
    try:
        rev = await redis.get(live_topics.REV_KEY)
        if (
            _wanted is not None
            and rev == _rev_seen
            and time.monotonic() - _built_at < REFRESH_EVERY
        ):
            return
        # The counter was read first, so a change during the build is seen next time.
        wanted = await topics_in_use(db, redis)
    except Exception as exc:
        log.warning("mqtt_topics_unknown", error=str(exc))
        return
    _rev_seen, _built_at = rev, time.monotonic()
    if wanted != _wanted:
        log.info(
            "mqtt_topics_in_use",
            topics=sum(map(len, wanted.values())),
            brokers=len(wanted),
        )
        _wanted = wanted
        for bid, event in _changed.items():
            if bid in wanted:  # otherwise _reconcile() closes the connection
                event.set()


def _wanted_for(broker_id: str) -> set[str]:
    return (_wanted or {}).get(broker_id, set())


async def _reconcile():
    db, redis = get_db(), get_redis()
    await _refresh_topics(db, redis)
    if _wanted is None:
        return  # what to subscribe to isn't known yet
    brokers = await db.mqtt_brokers.find({"active": True, "type": "external"}).to_list(
        100
    )
    # A broker none of whose topics are in use isn't connected to at all.
    needed = {str(b["_id"]): b for b in brokers if _wanted_for(str(b["_id"]))}

    # Stop tasks for removed, deactivated and unused brokers
    for bid in list(_tasks.keys()):
        if bid not in needed:
            _tasks[bid].cancel()
            del _tasks[bid]
            _changed.pop(bid, None)

    # Start tasks for new brokers
    for bid, broker in needed.items():
        if bid not in _tasks or _tasks[bid].done():
            _tasks[bid] = asyncio.create_task(_subscribe(bid, broker))

    for broker in brokers:
        if str(broker["_id"]) not in needed:
            await redis.set(f"mqtt:bridge:{broker['_id']}:state", "idle", ex=60)

    # Open connections stay "connected" however long their topics are quiet.
    for bid in sorted(_connected & needed.keys()):
        await redis.set(f"mqtt:bridge:{bid}:state", "connected", ex=CONNECTED_TTL)


def _refused(result) -> bool:
    """Whether a SUBACK refused the topic (a code of 128 or more)."""
    return any(
        getattr(code, "is_failure", False) or (isinstance(code, int) and code >= 128)
        for code in result or ()
    )


async def _sync_topics(client, broker_id: str, subscribed: set[str], qos: int) -> bool:
    """Make the open connection's subscriptions match the topics in use, one
    topic at a time, so a topic the broker refuses doesn't stop the others.
    Returns whether the two match now."""
    wanted = _wanted_for(broker_id)
    complete = True
    for topic in sorted(subscribed - wanted):
        try:
            await client.unsubscribe(topic)
            subscribed.discard(topic)
        except Exception as exc:
            complete = False
            log.warning(
                "mqtt_unsubscribe_failed",
                broker_id=broker_id,
                topic=topic,
                error=str(exc),
            )
    for topic in sorted(wanted - subscribed):
        try:
            if _refused(await client.subscribe(topic, qos=qos)):
                raise aiomqtt.MqttError("refused by the broker")
            subscribed.add(topic)
        except Exception as exc:
            complete = False
            log.warning(
                "mqtt_subscribe_failed",
                broker_id=broker_id,
                topic=topic,
                error=str(exc),
            )
    return complete


async def _follow_topics(client, broker_id: str, qos: int) -> None:
    """Runs beside the message loop of one connection: subscribes when it opens,
    and again whenever the topics in use change."""
    subscribed: set[str] = set()
    changed = _changed.setdefault(broker_id, asyncio.Event())
    while True:
        changed.clear()
        complete = await _sync_topics(client, broker_id, subscribed, qos)
        try:
            await asyncio.wait_for(
                changed.wait(), timeout=None if complete else RETRY_EVERY
            )
        except TimeoutError:
            pass


async def _subscribe(broker_id: str, broker: dict):
    """Subscribe to one broker's topics in use and publish what arrives to Redis."""
    try:
        target = connection_args(broker["url"])
    except ValueError as exc:
        log.warning("mqtt_broker_url_invalid", broker_id=broker_id, error=str(exc))
        await get_redis().set(f"mqtt:bridge:{broker_id}:state", "invalid_url", ex=300)
        return
    username = broker.get("username")
    password = (
        decrypt(broker["password_encrypted"])
        if broker.get("password_encrypted")
        else None
    )
    reconnect_delay = broker.get("reconnect_delay_ms", 3000) / 1000

    while _running:
        # Before every connection: what the name resolves to can change (SC-11).
        try:
            await check_broker_host(target["hostname"], target["port"])
        except BrokerAddressError as exc:
            log.warning("mqtt_broker_refused", broker_id=broker_id, error=str(exc))
            try:
                await get_redis().set(
                    f"mqtt:bridge:{broker_id}:state", "refused_address", ex=300
                )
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
                log.info(
                    "mqtt_connected",
                    broker_id=broker_id,
                    host=target["hostname"],
                    port=target["port"],
                    tls="tls_context" in target,
                )
                await get_redis().set(
                    f"mqtt:bridge:{broker_id}:state", "connected", ex=CONNECTED_TTL
                )
                _connected.add(broker_id)
                follower = asyncio.create_task(
                    _follow_topics(client, broker_id, broker.get("qos_default", 1))
                )
                try:
                    async for message in client.messages:
                        topic = str(message.topic)
                        # Not one that was on its way when its topic was dropped.
                        if topic in _wanted_for(broker_id):
                            await _handle_message(broker_id, topic, message.payload)
                finally:
                    # Before the state below is written, so no refresh undoes it.
                    _connected.discard(broker_id)
                    follower.cancel()
        except asyncio.CancelledError:
            try:
                await get_redis().set(
                    f"mqtt:bridge:{broker_id}:state", "disconnected", ex=300
                )
            except Exception:
                pass
            return
        except Exception as exc:
            log.warning(
                "mqtt_connection_error",
                broker_id=broker_id,
                error=str(exc),
                retry_in=reconnect_delay,
            )
            try:
                await get_redis().set(
                    f"mqtt:bridge:{broker_id}:state", "reconnecting", ex=120
                )
            except Exception:
                pass
            await asyncio.sleep(reconnect_delay)


async def _handle_message(broker_id: str, topic: str, payload: bytes):
    redis = get_redis()
    value = (
        payload.decode("utf-8", errors="replace")
        if isinstance(payload, (bytes, bytearray))
        else str(payload)
    )

    # Cache latest value
    await redis.set(
        f"mqtt:latest:{broker_id}:{topic}", value, ex=live_topics.LATEST_SECONDS
    )

    now = datetime.now(UTC)
    envelope = json.dumps(
        {
            "broker_id": broker_id,
            "topic": topic,
            "value": value,
            "ts": now.isoformat(),
        }
    )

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
