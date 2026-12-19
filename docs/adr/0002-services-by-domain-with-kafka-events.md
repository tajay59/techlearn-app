# ADR-0002: Split the backend into services by domain, connected by Kafka events

| | |
|---|---|
| **Status** | Accepted |
| **Implementation** | Built |
| **Date** | Decided during the build, before 2026-12-15; recorded 2026-12-15 |
| **Deciders** | tajay59 |
| **Requirements** | TRD AVL-5, CAP-4 |
| **Related** | Replaces EngSpec §8.1 (one FastAPI application). [ADR-0003](0003-one-shared-mongodb-database.md), [ADR-0004](0004-nginx-and-kong-in-front-services-check-tokens.md), [ADR-0023](0023-kafka-kraft-mode.md) |

## Context

The EngSpec designed one FastAPI application with a router per area, a thread pool for FFmpeg and in-process search indexing (§8.1). The build split it into separate services. No record of why survives; the reasons below are reconstructed from the code and from the EngSpec's scale-out plan (§26.2):

- Heavy or fragile work (video transcoding, long-lived MQTT connections to outside brokers, SMTP) shouldn't be able to slow down or crash reading.
- Some work reacts to changes elsewhere: the search index follows saves, notifications follow workflow steps, e-mails follow sign-ups.
- The EngSpec expected to scale out later.

## Options considered

1. **Modular monolith (the EngSpec).** One image and one process pool, routers per domain, background work in a task queue. Lowest memory and fewest moving parts; one deploy unit; one transaction can span domains. A crash or a blocked event loop affects everything.
2. **Services by domain, connected by an event bus.** Failures are contained per service, and slow work happens out of the request path. Costs memory, network hops and operational effort.
3. **Services that call each other over HTTP.** Simpler than a bus, but every call is a runtime dependency, so one service being down breaks others.

## Decision

Option 2, as built:

- Nine FastAPI services, one per domain: `auth-svc`, `user-svc`, `tutorial-svc`, `asset-svc`, `settings-svc`, `search-svc`, `mqtt-svc`, `notif-svc` and `shop-svc`. Each is its own Docker image, built from its own folder. The `asset-svc` image also runs the Celery worker and beat ([ADR-0014](0014-video-transcoding-in-celery.md)).
- Services never call each other over HTTP. When one service must react to another's change, the first publishes an event on Kafka and the second consumes it (TAD section 7.2).
- An event is published only after the database write it describes has succeeded.

## Consequences

- **Isolation works.** Published tutorials can still be read while `notif-svc`, `search-svc`, `mqtt-svc` or the Celery worker is down (TRD AVL-5; TAD section 13.2). E-mails wait in Kafka while `notif-svc` is down.
- **Memory.** About 1.4 GB at idle with one worker per service, and 3.2 GB with the default two. Kafka and ZooKeeper alone have 768 MB of limits on the shared server; [ADR-0023](0023-kafka-kraft-mode.md) removes ZooKeeper.
- **Runtime isolation, not independent releases.** All services share one database ([ADR-0003](0003-one-shared-mongodb-database.md)) and are released together under one image tag ([ADR-0018](0018-build-once-promote-by-tag.md)). The split buys failure isolation and separate sizing; it does not let a service be released on its own.
- **Copied code.** There is no shared Python package: `utils/auth.py`, `db/mongodb.py`, the Kafka producer, the security-headers middleware and the health endpoint are copied into each service. A fix to one usually belongs in all of them (TAD RISK-19).
- **Lost events.** Publishing after the write means an event is lost if Kafka fails in between. No outbox exists (TAD RISK-14).
- **Routing.** Every new API prefix needs a Kong route as well as the router in the service ([ADR-0004](0004-nginx-and-kong-in-front-services-check-tokens.md)).
- If the copied code becomes the bigger cost, the first step is a shared internal package for the common helpers, not merging services.
