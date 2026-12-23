"""Every service keeps an idle connection open longer than uvicorn's own 5 seconds.

Kong uses its connections to the services again for up to 60 seconds. A service
that closes them sooner can do so just as Kong sends a request, which the person
then sees as a 502. Run inside a service's container:
  docker compose exec -T auth-svc python - < scripts/ci/keepalive_check.py
"""

import http.client
import sys
import time

SERVICES = {
    "auth-svc": 8001,
    "user-svc": 8002,
    "tutorial-svc": 8003,
    "asset-svc": 8004,
    "settings-svc": 8005,
    "search-svc": 8006,
    "mqtt-svc": 8007,
    "notif-svc": 8008,
    "shop-svc": 8010,
}
IDLE_SECONDS = 7


def ask(connection: http.client.HTTPConnection) -> None:
    connection.request("GET", "/api/v1/health")
    connection.getresponse().read()


connections = {}
for name, port in SERVICES.items():
    connections[name] = http.client.HTTPConnection(name, port, timeout=10)
    ask(connections[name])
    connections[name].auto_open = 0  # the same connection, or an error

time.sleep(IDLE_SECONDS)

closed = []
for name, connection in connections.items():
    try:
        ask(connection)
    except (http.client.HTTPException, OSError):
        closed.append(name)
if closed:
    sys.exit(f"closed an idle connection within {IDLE_SECONDS} s: {', '.join(closed)}")
