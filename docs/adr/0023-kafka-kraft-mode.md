# ADR-0023: Run Kafka without ZooKeeper (KRaft mode)

| | |
|---|---|
| **Status** | Accepted |
| **Implementation** | Built 2026-12-21 (issue #29): `confluentinc/cp-kafka:7.9.11` as one KRaft node (broker and controller), data on the `kafka_data` volume, a fixed `CLUSTER_ID`. `deploy.sh` removes the Kafka container when going back to a version with ZooKeeper, which can't read the KRaft data |
| **Date** | 2026-12-15 (TRD DEP-6) |
| **Deciders** | tajay59 (product owner) |
| **Requirements** | TRD DEP-6, CAP-4 |
| **Related** | [ADR-0002](0002-services-by-domain-with-kafka-events.md), [ADR-0020](0020-shared-host-slim-profile.md). `docker-compose.yml` (`kafka`, `zookeeper`) |

## Context

Kafka runs as `confluentinc/cp-kafka:7.6.0` with a separate ZooKeeper (`zookeeper:3.9.5`). Apache Kafka 4.0 removed ZooKeeper support, so the next major upgrade requires KRaft, Kafka's built-in metadata quorum. On the shared server ZooKeeper has a 256 MB limit.

## Options considered

1. **One Kafka node in KRaft mode**, acting as broker and controller.
2. **Stay on ZooKeeper.** No work now; blocks every Kafka upgrade past 3.x.
3. **Replace Kafka** with a lighter bus (Redis Streams, NATS). Less memory; every producer and consumer would change. Not evaluated in depth.

## Decision

Option 1: a single Kafka node in KRaft mode (combined broker and controller), without ZooKeeper. Topics stay automatically created.

## Consequences

- One container and up to 256 MB less, and the way to Kafka 4 is open.
- Switching needs a short stop of event delivery. Before it, let consumers catch up (especially `notif-svc`, so no e-mail is lost); after it, the new node starts with empty topics. The events are transient, so nothing else carries over.
- The image stays `confluentinc/cp-kafka` 7.9, which runs either way; Kafka 4 (Confluent Platform 8) is a later, separate upgrade.
- Going back to a version with ZooKeeper starts its Kafka empty too: Compose would give it the KRaft data, which it refuses, so `deploy.sh` removes the container first.
