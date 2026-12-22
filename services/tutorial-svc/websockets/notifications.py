"""WebSocket endpoint: WSS /ws/notifications?ticket=<ticket>

The ticket comes from POST /api/v1/notifications/ws-ticket. It is valid for 30
seconds and only once, so it is harmless in access logs (TAD RISK-12).

Close codes: 4000 origin not allowed, 4001 no ticket, 4003 unknown or used ticket,
4401 the sign-in session ended (ADR-0030).
"""

import json

from fastapi import WebSocket

from db.redis import get_redis
from routers.notifications import WS_TICKET_PREFIX
from websockets import hub


async def notifications_ws(websocket: WebSocket, ticket: str | None = None):
    if not hub.origin_allowed(websocket):
        await websocket.close(code=4000)
        return
    if not ticket:
        await websocket.close(code=4001)
        return
    raw = await get_redis().getdel(f"{WS_TICKET_PREFIX}{ticket}")
    if not raw:
        await websocket.close(code=4003)
        return
    claims = json.loads(raw)
    await websocket.accept()
    await hub.serve(
        websocket,
        [
            f"notifications:{claims['user_id']}",
            f"notifications:role:{claims['role']}",
        ],
        ticket=claims,
    )
