# ADR-0012: mqtt-svc subscribes to external brokers directly

| | |
|---|---|
| **Status** | Accepted |
| **Implementation** | Built. Since 2026-12-16: TLS for `mqtts://`, one subscriber per service (TAD RISK-10, RISK-15) |
| **Date** | Decided during the build, before 2026-12-15; recorded 2026-12-15 |
| **Deciders** | tajay59 |
| **Requirements** | PRD LIVE-1 to LIVE-5; TRD SEC-5, PERF-7 |
| **Related** | Replaces EngSpec §12.1 (internal Mosquitto bridging to external brokers). [ADR-0011](0011-redis-pub-sub-for-websocket-fan-out.md), [ADR-0013](0013-internal-mosquitto-broker-with-device-credentials.md), [ADR-0024](0024-pymongo-async-and-mongodb-9.md). `services/mqtt-svc/services/subscriber.py`. TAD section 10.4 |

## Context

Live-data blocks (chart, value, gauge, sensor feed) show messages from MQTT brokers that an admin connects: classroom devices, weather stations, cloud IoT brokers. The EngSpec planned to bridge each external broker into the internal Mosquitto with `mosquitto.conf` bridge sections, and have the backend subscribe to Mosquitto. A bridge is static configuration: adding a broker means editing a file and restarting, with the broker's password in that file.

## Options considered

1. **Mosquitto bridges** (EngSpec). Standard MQTT; configuration by file and restart.
2. **The backend connects to each external broker itself.** Brokers are managed at run time from the database; the password stays encrypted in MongoDB.
3. **Browsers connect to brokers directly** (MQTT over WebSocket). No backend work; exposes broker credentials or requires public brokers.

## Decision

Option 2, as built:

- Admins add, test, edit and remove brokers in the admin MQTT page (PRD LIVE-1). Passwords are encrypted with Fernet (`FERNET_KEY`) and never returned by the API (TRD SEC-5).
- `mqtt-svc` checks `mqtt_brokers` every 30 seconds and keeps one aiomqtt connection to each active external broker, subscribed to every topic (`#`) at the broker's default QoS, reconnecting after a delay when the connection drops.
- For each message it: drops a duplicate (the same value on the same topic within 5 seconds), caches the latest value (`mqtt:latest:{broker_id}:{topic}`, one hour), publishes to the Redis channel `mqtt:{broker_id}:{topic}`, appends to a 200-message tail for the admin page, and updates counters.
- Browsers receive the messages through `tutorial-svc` ([ADR-0011](0011-redis-pub-sub-for-websocket-fan-out.md)) and need no MQTT library.

## Consequences

- Brokers come and go without restarts, and their credentials stay on the server.
- **Everything on every broker flows through `mqtt-svc` and Redis**, including topics no tutorial uses, because the subscription is `#`. A busy broker costs CPU and Redis memory (one cached key per topic).
- **The subscriber runs in every uvicorn worker**, because it starts in the app's lifespan. With the default two workers each broker gets two connections, and the duplicate check can't help: its key uses Python's `hash()`, which differs between processes. Readers then see every message twice (TAD RISK-15). Production runs one worker, so it doesn't happen there yet; it will on the own server (TRD ENV-1). Fix: run the subscriber in exactly one process, and use a stable hash.
- **The duplicate check also drops real readings**: a sensor that reports the same value every second shows one point per 5 seconds. Once the subscriber runs once, decide whether the check is needed at all.
- **No TLS.** A broker URL starting `mqtts://` is accepted, but the connection is made without TLS, so it fails and the username and password cross the network unencrypted (RISK-10). Fix: connect with TLS for `mqtts://`, and refuse a plain connection to a broker that has a password, except on the internal network.
- `mqtt-svc` still uses Motor ([ADR-0024](0024-pymongo-async-and-mongodb-9.md)).
