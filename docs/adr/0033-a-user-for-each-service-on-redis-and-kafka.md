# ADR-0033: A user of its own for each service on Redis and Kafka

| | |
|---|---|
| **Status** | Accepted 2026-12-24, with the plan of Phase 2 |
| **Implementation** | Built 2026-12-27 with roadmap P2-19: Redis, then Kafka |
| **Date** | 2026-12-27 |
| **Deciders** | The product owner |
| **Requirements** | TRD SEC-12 |
| **Related** | [ADR-0023](0023-kafka-kraft-mode.md), [ADR-0027](0027-separate-durable-and-cache-redis.md); `redis/`, `kafka/start.sh`, `scripts/ops/gen-service-passwords.sh`, `docker-compose.yml` |

## Context

Each service signs in to MongoDB as its own user, with rights on the TechLearn database only. Redis and Kafka knew no users: a container on the internal network could use all of either. A service should reach its own data and no more, on all three.

What has to be true:

- The rights are written down once, beside the code, and a test says when a service needs one that isn't there.
- Nobody types or sees a password. A missing one stops a deploy before anything is stopped.
- Going back to the version before still works, on the same data.

## Options considered

1. **One password for everything on Redis** (`requirepass`). Simple, but every service that holds it can still read and change what belongs to another.
2. **A user for each service**, with the keys, channels and commands it uses. More to keep up to date: a new key or command needs a line.
3. **Client certificates.** Stronger against someone who listens on the network, but the network is one Docker bridge on one server, and certificates run out.

## Decision

Option 2.

- **Redis.** `redis/redis.users` and `redis/redis-cache.users` list what each user may do on each instance: `auth_svc`, `tutorial_svc`, `asset_svc`, `settings_svc`, `mqtt_svc`, `shop_svc`, `kong`, and `asset_celery` for the video worker and its clock, which run the queue and so need more than asset-svc's API. `redis/start.sh` adds the passwords and starts Redis; it doesn't start with a password missing.
- The user `default` is for people, and has a password and every right. Redis replays its append-only file as this user and leaves out what `default` may not do, so it can't be limited or be without rights.
- `health`, without a password, may only ask whether Redis answers.
- **Kafka.** The services sign in on port 9092 with SCRAM-SHA-512, as `auth_svc`, `user_svc`, `tutorial_svc`, `asset_svc` (the video worker too), `settings_svc`, `search_svc` and `notif_svc`. A second port, 9094, has no sign-in and listens inside the container only: for Kafka itself, its tools and the health check. The controller's port is closed to the network in the same way.
- Kafka keeps its users in its own data, and only a running Kafka can add them. `kafka/start.sh` does so at the first start, and again when a password has changed; the container is healthy once they are there, and the services wait for that. The data of a Kafka without users needs no change: topics, offsets and waiting events stay.
- Kafka's users have no limits by topic: each can read and write all of them. The rules (`kafka-acls`) would need a line for each topic and group, and seven services use 17 topics. It can be added later without a change in the services.
- **Passwords** are in `.env`, one for each user, made by `scripts/ops/gen-service-passwords.sh`, which adds what is missing and changes nothing else. `docker-compose.yml` names each as required, so `docker compose config`, the first thing that `deploy.sh` runs, stops when one is missing.
- **The API tests** run each service as its own Redis user, with the rules from the same two files. The stack smoke test runs the video worker with them too, and fails when Redis refused any user anything.

## Consequences

- A new key, channel or command needs a line in `redis/*.users`. Without it the service's API tests fail with `NoPermissionError`; the stack smoke test also fails when Redis refused anything while it ran.
- An upgrade of Celery, Kong or redis-py can start to use another command. The stack smoke test and the browser tests, which upload a video, are what finds it.
- `redis-cli` on the server needs the password: `docker compose exec redis sh -c 'REDISCLI_AUTH=$REDIS_PASSWORD_ADMIN redis-cli'`.
- Compose doesn't notice a change in a file that a container reads from the checkout. In production, Kong, Kafka and both Redis containers now carry the version in a label, so every deploy starts them again.
- The first start of Kafka after the upgrade takes about half a minute longer, while it makes the users. The services wait. An event that happens meanwhile goes to the outbox in MongoDB, as with any stop of Kafka.
- The version before knows no passwords, and starts Kafka without sign-in on the same data. So a rollback needs nothing but the deploy of that version.
- Kafka's tools go through port 9094: `docker compose exec kafka kafka-topics --bootstrap-server 127.0.0.1:9094 --list`.
- What the services send, the Redis passwords included, travels unencrypted on the Docker network of the one server. This must change if a service ever runs on another machine.
