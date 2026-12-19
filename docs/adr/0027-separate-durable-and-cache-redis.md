# ADR-0027: Keep data that must survive apart from cache in Redis

| | |
|---|---|
| **Status** | Accepted 2026-12-16 |
| **Implementation** | Built 2026-12-16 ([PR #16](https://github.com/tajay59/techlearn/pull/16)): `redis` and `redis-cache` |
| **Date** | 2026-12-15 |
| **Deciders** | Awaiting the product owner |
| **Requirements** | PRD BLD-9, ACC-3, MED-2; TRD SEC-1, SEC-2 |
| **Related** | [ADR-0005](0005-access-token-in-memory-refresh-token-in-cookie.md), [ADR-0007](0007-hard-editing-lock-in-redis.md), [ADR-0014](0014-video-transcoding-in-celery.md), [ADR-0020](0020-shared-host-slim-profile.md). TAD section 8.3 (Redis keys), RISK-13 |

## Context

One Redis instance holds two kinds of data:

- **Data that must not disappear before it expires**: editing locks, the refresh-token blocklist, sign-up and password-reset codes and reset tokens, the login lockout counters, one-time stream tokens, and the Celery queue.
- **Data that can be rebuilt or lost**: caches (published lists, categories, theme, banners, shop, storage quota), Kong's rate-limit counters, pub/sub traffic, and live MQTT values and statistics.

Redis runs with `allkeys-lru`: when it reaches its memory limit (256 MB in development, 64 MB on the shared server) it evicts whichever keys were used least recently, of either kind. So under pressure a lock can vanish (two editors), a blocklist entry can vanish (a revoked refresh token works again), or a queued video can vanish (recovered after 15 minutes by the beat job). A busy MQTT broker, which caches one key per topic ([ADR-0012](0012-mqtt-svc-subscribes-to-external-brokers.md)), is the most likely way to fill it.

## Options considered

1. **Two Redis instances.** `redis` for the data that must survive, with `noeviction` and an append-only file; `redis-cache` for everything else, with `allkeys-lru`. A second small container (about 10 to 20 MB), and services that cache need a second URL.
2. **One instance with `volatile-lru`**, which evicts only keys that have an expiry. The Celery queue would be safe, but locks, blocklist entries and codes all have expiries, so the main problem remains.
3. **One instance with `noeviction`** and enough memory. Nothing is evicted; when memory is full, every write fails, including caches and rate limits, which become errors.
4. **Keep it as it is**, and watch Redis's `evicted_keys` counter, sizing memory so it stays at zero.

## Decision

Accepted on 2026-12-16: option 1, built and deployed the same day. Monitor `evicted_keys` on `redis-cache` (Monitoring and Alerting Guide, documentation index #23); `redis` refuses writes instead of evicting, so watch its memory too.

## Consequences

If accepted:

- Locks, revocations, codes and queued jobs can't be evicted. If the durable instance fills up, writes to it fail loudly instead of losing data quietly.
- Caches and live data can use all of their memory without risk to the durable data.
- One more container in the memory budget, a second URL in the configuration, and a short list in the Data Schema of which keys go where.
