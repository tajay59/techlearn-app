# ADR-0013: Keep the internal Mosquitto broker public, with device credentials

| | |
|---|---|
| **Status** | Accepted |
| **Implementation** | Step 1 built 2026-12-16 ([PR #16](https://github.com/tajay59/techlearn/pull/16)): `allow_anonymous false`, so no client can connect until device credentials exist |
| **Date** | 2026-12-15 |
| **Deciders** | tajay59 (product owner) |
| **Requirements** | PRD LIVE-2, LIVE-5, LIVE-6 |
| **Related** | EngSpec §12.1. [ADR-0011](0011-redis-pub-sub-for-websocket-fan-out.md), [ADR-0012](0012-mqtt-svc-subscribes-to-external-brokers.md). `mosquitto/mosquitto.conf`, `nginx/nginx.conf` (`/ws/mqtt-broker/`), `services/mqtt-svc/routers/brokers.py` (`/internal/stats`). TAD section 14 (RISK-9) |

## Context

Mosquitto runs as TechLearn's internal broker. It listens on 1883 (MQTT, inside the Docker network) and 9001 (MQTT over WebSocket), with `allow_anonymous true` and persistence on. nginx publishes the WebSocket listener at `/ws/mqtt-broker/`, so it is reachable from the internet at `wss://tutorials.yanacreations.com/ws/mqtt-broker/`.

Nothing in TechLearn uses it. `mqtt-svc` subscribes only to brokers of type `external` ([ADR-0012](0012-mqtt-svc-subscribes-to-external-brokers.md)), the SPA never connects to Mosquitto, and the admin page's "internal broker" figures come from Redis keys that nothing writes, with fixed fallbacks (99.98% uptime, version "2.0.18").

So anyone can publish and subscribe on it without credentials, and retained messages are kept on disk.

## Options considered

1. **Remove it**: the container, its volume, the nginx route and the placeholder figures. Bring a broker back if PRD LIVE-6 is ever built.
2. **Keep it inside the Docker network only**, closing the public route.
3. **Keep it public, with authentication and per-device topic permissions**, so devices such as classroom boards can publish to TechLearn directly, without an outside broker.

## Decision

Option 3, decided by the product owner on 2026-12-15:

1. **Close anonymous access now**, before anything else is built: `allow_anonymous false`. Nothing depends on the broker, so nothing breaks; until device credentials exist, no one can connect.
2. **Device credentials.** Mosquitto's dynamic security plugin holds clients, roles and topic permissions. `mqtt-svc` administers it through the `$CONTROL/dynamic-security/v1` topic with its own admin account, whose password is in `.env`. In the admin MQTT page, an admin creates a credential: a username, a generated password shown once, and permissions limited to one topic prefix (for example `devices/{username}/#`), publish-only by default.
3. **Into the live-data path.** `mqtt-svc` subscribes to the internal broker the same way it subscribes to external ones, so device data reaches live-data blocks through Redis and `/ws/mqtt` ([ADR-0011](0011-redis-pub-sub-for-websocket-fan-out.md)). Browsers keep reading through `tutorial-svc`, never from Mosquitto directly.
4. **Real figures.** The admin page reads the broker's `$SYS` topics instead of placeholders (PRD LIVE-5).
5. **Limits** protect the server: a maximum message size, a maximum number of connections, limits on queued and retained messages, and nginx connection limits on `/ws/mqtt-broker/`.
6. **Encrypted only.** Devices connect with `wss://` on port 443, through the edge's TLS. Port 1883 stays inside the Docker network.

## Consequences

- Devices can stream to tutorials without an external broker, which covers part of PRD LIVE-6.
- The broker becomes a public, authenticated entry point. The Security and Threat Model (documentation index #8) must cover it: password strength, topic permissions, limits, and what a stolen device credential can do.
- Device credentials live in Mosquitto's data volume (`mosquitto_data`, passwords stored hashed), so that volume joins the backups (TRD AVL-2).
- Mosquitto's 32 MB memory cap on the shared server may need raising with many devices.
- Assumption to confirm: only admins issue device credentials (TAD section 17).
