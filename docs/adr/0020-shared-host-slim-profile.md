# ADR-0020: On the shared server, a slim profile with hard memory caps

| | |
|---|---|
| **Status** | Accepted, until TechLearn moves to its own server (TRD ENV-1, by 2027-03-31) |
| **Implementation** | Built |
| **Date** | 2026-12-15 |
| **Deciders** | tajay59 (product owner) |
| **Requirements** | TRD CAP-4, ENV-1, SEC-6, SEC-10 |
| **Related** | [ADR-0019](0019-manual-deploys.md), [ADR-0027](0027-separate-durable-and-cache-redis.md). `docker-compose.shared-host.yml`, deployment.md. TAD section 11 |

## Context

Production runs on a VPS with 5.8 GB of RAM, shared with four other projects. With its default settings TechLearn uses about 3.2 GB at idle. Another project's nginx already owns ports 80 and 443 and terminates TLS for every site on the server.

## Options considered

1. **Add RAM to the server.** Costs money; the projects still compete for memory.
2. **A slim profile with hard caps**, so TechLearn can't push its neighbours out of memory.
3. **Move TechLearn to its own server now.**

## Decision

Option 2, decided by the product owner on 2026-12-15, as a third Compose layer, `docker-compose.shared-host.yml`, selected by `COMPOSE_FILE` in the server's `.env`:

- TechLearn's nginx listens only on the Docker bridge gateway (`172.19.0.1:8490`); the edge nginx terminates TLS and forwards to it.
- One uvicorn worker per service, one Kong worker, smaller JVM heaps for Kafka and ZooKeeper, a 0.25 GB MongoDB cache, 64 MB for Redis, and one Celery job at a time.
- A memory limit on every container, and every container inside the systemd slice `techlearn.slice` with `MemoryMax=1800M`. If TechLearn outgrows its budget, the kernel reclaims or kills inside TechLearn, never another project.

Later decision of the same day: TechLearn moves to its own server at the same provider by 2027-03-31 (TRD ENV-1). This layer is then dropped.

## Consequences

- About 1.4 GB at idle, and the other projects are protected.
- **Less capacity.** With one worker per service, TRD CAP-1 (500 readers at once) is unlikely to be met here; it is to be measured on the own server.
- **Redis has only 64 MB** and evicts keys when full, which raises the chance of losing locks, blocklist entries and queued jobs (TAD RISK-13, [ADR-0027](0027-separate-durable-and-cache-redis.md)).
- Argon2id password hashing needs the `auth-svc` and `user-svc` limits raised from 160 MB to 320 MB (TRD SEC-10).
- When the own server comes, its compose setup must also terminate TLS itself, which the shared server's edge does today.
