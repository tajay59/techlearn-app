# ADR-0024: PyMongo's async API in every service, and MongoDB 9

| | |
|---|---|
| **Status** | Accepted |
| **Implementation** | Partly built. Every service uses PyMongo's async API, `mqtt-svc` since 2026-12-22; Motor is gone. MongoDB 9.0 is built in two steps, 8.0 then 9.0 (issue #30), with a check in `deploy.sh` that refuses a skipped step or a feature compatibility version not yet raised |
| **Date** | 2026-12-15 (TRD DEP-7, DEP-8) |
| **Deciders** | tajay59 (product owner) |
| **Requirements** | TRD DEP-7, DEP-8, AVL-2 |
| **Related** | [ADR-0003](0003-one-shared-mongodb-database.md), [ADR-0012](0012-mqtt-svc-subscribes-to-external-brokers.md) |

## Context

MongoDB has deprecated Motor in favour of PyMongo's own async API (`AsyncMongoClient`). Eight services already use it, with explicit timeouts; `mqtt-svc` still uses Motor. MongoDB runs as `mongo:7`, an image tag another project on the shared server also uses.

## Options considered

1. **Move everything to PyMongo async, and upgrade MongoDB to 9 in place, one major version at a time.**
2. **Keep Motor in `mqtt-svc`.** Works today; a deprecated driver.
3. **Stay on MongoDB 7.** No work; falls behind on support.

## Decision

Option 1 (TRD DEP-7 and DEP-8):

- `mqtt-svc` moves to `AsyncMongoClient` with the same timeouts as the other services; Motor is removed.
- Production, CI and development run MongoDB 9.0 (`mongo:9.0`). The production database is upgraded in place, 7.0 → 8.0 → 9.0. Before each step a full backup is taken and its restore checked; after each step the app is checked, and the feature compatibility version is raised before the next step.
- The PyMongo version in use must support MongoDB 9.0.

## Consequences

- One driver everywhere.
- **No backups exist yet** (TRD AVL-2), so the first upgrade step needs a backup made by hand.
- After the upgrade, TechLearn no longer shares the `mongo` image tag with the other project; only the Redis and Kong tags remain shared.
- Developers upgrade their local databases the same way, or start from an empty one.
