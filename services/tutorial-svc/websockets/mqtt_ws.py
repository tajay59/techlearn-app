"""WebSocket endpoint: WSS /ws/mqtt?broker_id=X&topic=some/topic

Streams the live values mqtt-svc publishes on mqtt:{broker_id}:{topic}, starting
with the latest cached value so a block doesn't start blank. Public: the topics
an author puts in a tutorial are readable by its readers. Exact topics only;
MQTT wildcards are not supported here.
"""
import json

from fastapi import WebSocket

from db.redis import get_cache
from websockets import hub


async def mqtt_ws(websocket: WebSocket, broker_id: str, topic: str):
    if not hub.origin_allowed(websocket):
        await websocket.close(code=4000)
        return
    await websocket.accept()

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
