# ADR-0011: Redis pub/sub carries everything that reaches browsers live

| | |
|---|---|
| **Status** | Accepted |
| **Implementation** | Built. Since 2026-12-16, one subscription per worker instead of one per socket (TAD RISK-16) |
| **Date** | Decided during the build, before 2026-12-15; recorded 2026-12-15 |
| **Deciders** | tajay59 |
| **Requirements** | PRD NTF-1 to NTF-6, LIVE-3, LIVE-4; TRD PERF-7, CAP-1 |
| **Related** | EngSpec §8.2. [ADR-0012](0012-mqtt-svc-subscribes-to-external-brokers.md). `services/tutorial-svc/websockets/`, `scripts/verify_ws_fanout.py`. TAD section 7.3 |

## Context

Notifications and live MQTT values have to reach browsers that are connected to any uvicorn worker of `tutorial-svc`, or, later, to any of several replicas. A Kafka event is received by one worker only (one consumer group per service), so that worker can't push to sockets held by another. The EngSpec's in-process connection manager (§8.2) works with one process only.

## Options considered

1. **In-process registry of sockets.** Simplest; breaks with more than one worker.
2. **Redis pub/sub.** Every worker subscribes to the channels its sockets need; whoever has a message publishes it once.
3. **A dedicated real-time server** (for example Centrifugo). Built for the job; another container and protocol.

## Decision

Option 2, as built:

- **Channels**: `notifications:{user_id}` for each user; `mqtt:{broker_id}:{topic}` for each broker topic.
- **Publishers**: `tutorial-svc`'s Kafka consumer (workflow and video notifications) and `mqtt-svc`'s subscriber ([ADR-0012](0012-mqtt-svc-subscribes-to-external-brokers.md)).
- **Subscribers**: each WebSocket connection to `tutorial-svc` opens its own Redis subscription for its channel and forwards every message.
- Notifications are also stored in the `notifications` collection, so a user who was offline sees them later. For live data, the latest value is cached (`mqtt:latest:{broker_id}:{topic}`, one hour) and sent first when a socket opens.
- Both WebSocket endpoints, `/ws/notifications` (token required) and `/ws/mqtt` (token optional), run in `tutorial-svc` (uvicorn with `wsproto`), reached from nginx directly. Each checks `Origin` against `WS_ALLOWED_ORIGINS`; a request without an `Origin` header (not a browser) is allowed.

## Consequences

- Works across workers and replicas; `scripts/verify_ws_fanout.py` checks delivery and channel isolation.
- **Delivery is at most once.** A message published while a browser is reconnecting is lost. Stored notifications and the cached latest value cover the gap.
- **One Redis connection per open socket.** 500 readers at once (TRD CAP-1) means 500 Redis subscriptions; a notification to a role reads every user with that role from `users` (TAD RISK-16). A single subscription per worker, routing messages in memory, would scale further.
- **Every topic is readable by anyone** who passes the origin check, or who sends no `Origin`. That fits public topics (PRD LIVE-4). The token is decoded but not used; per-topic access control doesn't exist yet.
- Tokens in the query string end up in access logs (RISK-12).
