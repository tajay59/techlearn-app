import json
from datetime import UTC, datetime

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, field_validator

from db.mongodb import get_db
from db.redis import get_redis
from services.broker_address import BrokerAddressError, check_broker_host
from services.broker_url import connection_args
from services.crypto import decrypt, encrypt
from techlearn_common.mongo import object_id
from techlearn_common.paging import Paging
from utils.auth import get_current_user, require_admin

broker_router = APIRouter()  # /api/v1/mqtt/brokers — JWT protected
public_router = APIRouter()  # /api/v1/mqtt          — public endpoints


class BrokerCreate(BaseModel):
    name: str
    type: str = "external"
    url: str
    username: str | None = None
    password: str | None = None
    qos_default: int = 1
    reconnect_delay_ms: int = 3000
    bridge_enabled: bool = False
    active: bool = True

    @field_validator("url")
    @classmethod
    def _valid_url(cls, v: str) -> str:
        connection_args(v)
        return v.strip()


class BrokerUpdate(BaseModel):
    name: str | None = None
    url: str | None = None
    username: str | None = None
    password: str | None = None
    qos_default: int | None = None
    reconnect_delay_ms: int | None = None
    bridge_enabled: bool | None = None
    active: bool | None = None

    @field_validator("url")
    @classmethod
    def _valid_url(cls, v: str | None) -> str | None:
        if v is not None:
            connection_args(v)
            return v.strip()
        return v


def _serialise(broker: dict) -> dict:
    broker["id"] = str(broker.pop("_id"))
    broker.pop("password_encrypted", None)
    if "created_by" in broker and broker["created_by"]:
        broker["created_by"] = str(broker["created_by"])
    return broker


async def _require_public_address(url: str) -> None:
    """422 unless the broker's host is at a public address (Security SC-11)."""
    target = connection_args(url)
    try:
        await check_broker_host(target["hostname"], target["port"])
    except BrokerAddressError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


# ── Broker CRUD ────────────────────────────────────────────────────────────────


@broker_router.get("")
async def list_brokers(
    paging: Paging = Depends(),
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    brokers, total = await paging.find(
        db.mqtt_brokers, {}, [("created_at", 1), ("_id", 1)]
    )
    return paging.answer([_serialise(b) for b in brokers], total)


@broker_router.post("", status_code=201)
async def create_broker(
    body: BrokerCreate,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    user_id, role = current_user
    require_admin(role)
    await _require_public_address(body.url)
    doc = {
        "name": body.name,
        "type": body.type,
        "url": body.url,
        "username": body.username,
        "password_encrypted": encrypt(body.password) if body.password else None,
        "qos_default": body.qos_default,
        "reconnect_delay_ms": body.reconnect_delay_ms,
        "bridge_enabled": body.bridge_enabled,
        "active": body.active,
        "created_by": ObjectId(user_id) if user_id else None,
        "created_at": datetime.now(UTC),
    }
    result = await db.mqtt_brokers.insert_one(doc)
    doc["_id"] = result.inserted_id
    return _serialise(doc)


@broker_router.put("/{broker_id}")
async def update_broker(
    broker_id: str,
    body: BrokerUpdate,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    _, role = current_user
    require_admin(role)
    updates = {k: v for k, v in body.model_dump(exclude_none=True).items()}
    if "url" in updates:
        await _require_public_address(updates["url"])
    if "password" in updates:
        updates["password_encrypted"] = encrypt(updates.pop("password"))
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")
    result = await db.mqtt_brokers.update_one(
        {"_id": object_id(broker_id)}, {"$set": updates}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404)
    broker = await db.mqtt_brokers.find_one({"_id": object_id(broker_id)})
    return _serialise(broker)


@broker_router.delete("/{broker_id}", status_code=204)
async def delete_broker(
    broker_id: str,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    _, role = current_user
    require_admin(role)
    broker = await db.mqtt_brokers.find_one({"_id": object_id(broker_id)})
    if not broker:
        raise HTTPException(status_code=404)
    if broker.get("type") == "internal":
        raise HTTPException(status_code=400, detail="Cannot delete the internal broker")
    await db.mqtt_brokers.delete_one({"_id": object_id(broker_id)})


@broker_router.post("/{broker_id}/test")
async def test_broker(
    broker_id: str,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    """Attempt a live connection to the broker and return status."""
    _, role = current_user
    require_admin(role)
    broker = await db.mqtt_brokers.find_one({"_id": object_id(broker_id)})
    if not broker:
        raise HTTPException(status_code=404)

    import aiomqtt

    username = broker.get("username")
    password = (
        decrypt(broker["password_encrypted"])
        if broker.get("password_encrypted")
        else None
    )
    try:
        target = connection_args(broker["url"])
        await check_broker_host(target["hostname"], target["port"])
    except ValueError as exc:
        return {"status": "error", "message": str(exc)}

    try:
        async with aiomqtt.Client(
            **target, username=username, password=password, timeout=5
        ):
            pass
        return {"status": "ok", "message": "Connection successful"}
    except Exception as exc:
        return {"status": "error", "message": str(exc)}


# ── Admin dashboard endpoints ─────────────────────────────────────────────────


@broker_router.get("/internal/stats")
async def get_internal_stats(
    current_user: tuple = Depends(get_current_user),
):
    """The internal Mosquitto broker. Anonymous access is off and device
    credentials are not built yet (ADR-0013), so no client can connect; real
    figures from the broker's $SYS topics come with that work. Until then this
    says so, instead of the placeholder figures it used to return (TAD RISK-26)."""
    _, role = current_user
    require_admin(role)
    return {
        "status": "closed",
        "message": "Anonymous access is off. Devices can connect once device credentials are built (ADR-0013).",
        "active_clients": 0,
        "topic_count": 0,
        "throughput_pm": 0.0,
        "drop_rate": 0.0,
        "uptime_secs": None,
        "broker_version": None,
        "sparkline": [0] * 20,
        "healthy": True,
        "uptime_pct": None,
    }


@broker_router.get("/bridges/state")
async def get_bridge_states(
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
    redis=Depends(get_redis),
):
    """Return connection state and live stats for each external bridge."""
    _, role = current_user
    require_admin(role)
    brokers = (
        await db.mqtt_brokers.find({"type": "external"})
        .sort("created_at", 1)
        .to_list(100)
    )
    result = []
    for b in brokers:
        bid = str(b["_id"])
        state_raw = await redis.get(f"mqtt:bridge:{bid}:state")
        topics_raw = await redis.get(f"mqtt:bridge:{bid}:topics")
        tput_raw = await redis.get(f"mqtt:bridge:{bid}:throughput_pm")
        tls_raw = await redis.get(f"mqtt:bridge:{bid}:tls_version")
        result.append(
            {
                "id": bid,
                "name": b["name"],
                "url": b["url"],
                "bridge_enabled": b.get("bridge_enabled", False),
                "active": b.get("active", True),
                "state": (state_raw or "disconnected").lower(),
                "tls_version": tls_raw
                or ("TLS" if b["url"].startswith("mqtts") else None),
                "topics": int(topics_raw or 0),
                "throughput_pm": float(tput_raw or 0.0),
            }
        )
    return result


@broker_router.get("/topics")
async def list_topics(
    current_user: tuple = Depends(get_current_user),
    redis=Depends(get_redis),
):
    """Return topics seen in Redis with subscriber counts."""
    _, role = current_user
    require_admin(role)
    # Keys: mqtt:latest:{broker_id}:{topic}
    keys = await redis.keys("mqtt:latest:*")
    topic_counts: dict[str, int] = {}
    for key in keys:
        parts = key.split(":", 3)
        if len(parts) == 4:
            topic = parts[3]
            topic_counts[topic] = topic_counts.get(topic, 0) + 1
    # Sort by count desc, return top 20
    sorted_topics = sorted(topic_counts.items(), key=lambda x: -x[1])[:20]
    return [{"topic": t, "count": c} for t, c in sorted_topics]


@broker_router.get("/payload-tail")
async def payload_tail(
    limit: int = Query(default=20, le=100),
    current_user: tuple = Depends(get_current_user),
    redis=Depends(get_redis),
):
    """Return the most recent N MQTT messages from the tail list in Redis."""
    _, role = current_user
    require_admin(role)
    raw = await redis.lrange("mqtt:tail", 0, limit - 1)
    messages = []
    for item in raw:
        try:
            messages.append(json.loads(item))
        except Exception:
            pass
    return messages


# ── Public endpoints ───────────────────────────────────────────────────────────


@public_router.get("/latest")
async def get_latest(
    broker_id: str = Query(...),
    topic: str = Query(...),
    current_user: tuple = Depends(get_current_user),
    redis=Depends(get_redis),
):
    """Return the last cached MQTT value for a broker+topic. Authors, editors and
    admins only: readers get values through /ws/mqtt, which limits everyone else
    to the topics published tutorials use (Security model SD-2)."""
    _, role = current_user
    if role not in ("author", "editor", "admin"):
        raise HTTPException(status_code=403, detail="Authors, editors and admins only")
    key = f"mqtt:latest:{broker_id}:{topic}"
    value = await redis.get(key)
    if value is None:
        raise HTTPException(status_code=404, detail="No data cached for this topic")
    return {"broker_id": broker_id, "topic": topic, "value": value}
