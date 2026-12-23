# ADR-0012: mqtt-svc subscribes to external brokers directly

| | |
|---|---|
| **Status** | Accepted |
| **Implementation** | Built. Since 2026-12-16: TLS for `mqtts://`, one subscriber per service (TAD RISK-10, RISK-15). Amended 2026-12-21: only the topics in use, not `#` (see "Amendment", accepted 2026-12-21) |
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
- (Until the amendment below.) **Everything on every broker flows through `mqtt-svc` and Redis**, including topics no tutorial uses, because the subscription is `#`. A busy broker costs CPU and Redis memory (one cached key per topic).
- **The subscriber runs in every uvicorn worker**, because it starts in the app's lifespan. With the default two workers each broker gets two connections, and the duplicate check can't help: its key uses Python's `hash()`, which differs between processes. Readers then see every message twice (TAD RISK-15). Production runs one worker, so it doesn't happen there yet; it will on the own server (TRD ENV-1). Fix: run the subscriber in exactly one process, and use a stable hash.
- **The duplicate check also drops real readings**: a sensor that reports the same value every second shows one point per 5 seconds. Once the subscriber runs once, decide whether the check is needed at all.
- **No TLS.** A broker URL starting `mqtts://` is accepted, but the connection is made without TLS, so it fails and the username and password cross the network unencrypted (RISK-10). Fix: connect with TLS for `mqtts://`, and refuse a plain connection to a broker that has a password, except on the internal network.
- `mqtt-svc` used Motor until 2026-12-22; it has the services' shared MongoDB connection now ([ADR-0024](0024-pymongo-async-and-mongodb-9.md)).

## Amendment 2026-12-21: only the topics in use

Security SD-2 decided that mqtt-svc subscribes only to the topics in use. How that is built:

- **In use** are the topics of live-data blocks in every tutorial that isn't archived: the published version, the latest save, and the versions under review or approved. A topic an author, editor or admin opens in `/ws/mqtt` counts for 6 hours too, so a block shows values in the builder before it is saved.
- **mqtt-svc builds the list itself** from `tutorials` and `versions`. tutorial-svc raises a counter in the cache Redis when the list may have changed; mqtt-svc checks it every 10 seconds, and rebuilds every 5 minutes anyway. Which blocks read which topics is in the shared package (`techlearn_common.live_topics`, [ADR-0028](0028-shared-python-package.md)), so the reader check and the subscriber can't differ.
- **When the list can't be built, the subscriptions stay as they are.** It never falls back to `#`, and a topic with a wildcard is left out.
- **A broker with no topic in use isn't connected to**; its state is `idle`.

What it costs: the admin page no longer shows every topic a broker carries, so it can't be used to discover topics; and a new topic's first value can take about 10 seconds. Each rebuild reads one or two versions per tutorial, which is small for hundreds of tutorials; at the thousands of TRD CAP-2, store the pairs on the version when it is saved instead.
