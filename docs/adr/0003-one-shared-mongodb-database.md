# ADR-0003: One MongoDB database shared by all services

| | |
|---|---|
| **Status** | Accepted |
| **Implementation** | Built |
| **Date** | Decided during the build, before 2026-12-15; recorded 2026-12-15 |
| **Deciders** | tajay59 |
| **Requirements** | TRD AVL-2, AVL-4 |
| **Related** | EngSpec §13. [ADR-0002](0002-services-by-domain-with-kafka-events.md), [ADR-0024](0024-pymongo-async-and-mongodb-9.md). TAD section 8 |

## Context

After the split into services ([ADR-0002](0002-services-by-domain-with-kafka-events.md)), the usual next step is a database per service, so each service owns its data and others reach it only through its API or its events. The EngSpec designed one database, and many features need data from two domains at once: a tutorial list shows author names, a login reads the open-registration setting, a notification goes to every editor.

## Options considered

1. **A database per service.** Strong ownership. Cross-domain reads need API calls or copies of data kept current by events. More work, and more memory if each has its own server.
2. **One database, each collection owned by one service, other services read only.** One server, simple joins; ownership is a convention.
3. **One database with unrestricted access.** Simplest; nothing stops a service from changing another's data.

## Decision

As built, between options 2 and 3: one MongoDB database, `techlearn`, on a single node. Each collection has an owner service (TAD section 8.2), but some services read, and two write, collections they don't own:

| Service | Reads | Writes |
|---|---|---|
| `auth-svc` | `users`, `platform_settings` | `users` (sign-up, password reset, last login) |
| `tutorial-svc` | `users` (names; who gets role notifications) | |
| `search-svc` | `versions` | `tutorials.search_text` |
| `asset-svc` | `tutorials` | |

`user-svc` creates the indexes for `users`, `tutorials`, `versions`, `assets`, `progress`, `analytics_events` and `mqtt_brokers` at startup (`db/indexes.py`); `asset-svc`, `shop-svc` and `tutorial-svc` create some of their own.

From now on, the owner service alone changes a collection's shape. The Data Schema (documentation index #4) lists each collection's owner and every service that reads or writes it, and a new cross-service access is added there in the same pull request.

## Consequences

- One backup and one restore cover all data (TRD AVL-2).
- No data is copied between services, so nothing goes stale.
- A change to the shape of `users` or `tutorials` can break another service, and no test or schema validation catches it today. Changes must be additive, which also keeps rollback safe (TRD AVL-4).
- One MongoDB node: no automatic failover (TRD section 13).
- If a service is ever split out to scale on its own, its collections have to be moved first, and every cross-service read in the table above has to become an API call or an event.
