"""WebSocket endpoint: WSS /ws/mqtt?broker_id=X&topic=some/topic[&ticket=T]

Streams the live values mqtt-svc publishes on mqtt:{broker_id}:{topic}, starting
with the latest cached value so a block doesn't start blank. Exact topics only;
MQTT wildcards are not supported here.

Who may read what (Security model SD-2, utils/mqtt_access.py): without a
ticket, or with a student's, only the broker and topic pairs that published
tutorials use. With an author's, editor's or admin's ticket (POST
/api/v1/notifications/ws-ticket, single use, 30 seconds), any topic; the pair
is recorded so that mqtt-svc subscribes to it (techlearn_common.live_topics).

Close codes: 4000 origin not allowed; 4003 unknown or used ticket, or a topic
this reader may not read. The connection is accepted first, so the browser sees
the code and stops retrying.
"""
import json

from fastapi import WebSocket

from db.mongodb import get_db
from db.redis import get_cache, get_redis
from routers.notifications import WS_TICKET_PREFIX
from utils import mqtt_access
from websockets import hub


async def _may_read(broker_id: str, topic: str, ticket: str | None) -> bool:
    if ticket:
        raw = await get_redis().getdel(f"{WS_TICKET_PREFIX}{ticket}")
        if not raw:
            return False
        if json.loads(raw).get("role") in mqtt_access.ANY_TOPIC_ROLES:
            # mqtt-svc subscribes only to the pairs in use; this one may be new.
            await mqtt_access.record_request(get_cache(), broker_id, topic)
            return True
    return await mqtt_access.is_public(get_cache(), get_db(), broker_id, topic)


async def mqtt_ws(websocket: WebSocket, broker_id: str, topic: str, ticket: str | None = None):
    if not hub.origin_allowed(websocket):
        await websocket.close(code=4000)
        return
    await websocket.accept()
    if not await _may_read(broker_id, topic, ticket):
        await websocket.close(code=4003)
        return

    first = None
    try:
        cached = await get_cache().get(f"mqtt:latest:{broker_id}:{topic}")
    except Exception:
        cached = None
    if cached:
        first = json.dumps({
            "broker_id": broker_id,
            "topic": topic,
            "value": cached,
            "ts": None,
            "cached": True,
        })
    await hub.serve(websocket, [f"mqtt:{broker_id}:{topic}"], first)
