# ADR-0007: A hard editing lock, held in Redis

| | |
|---|---|
| **Status** | Accepted |
| **Implementation** | Built |
| **Date** | Decided during the build, before 2026-12-15; recorded 2026-12-15 |
| **Deciders** | tajay59 |
| **Requirements** | PRD BLD-9, ADM-5, PUB-6 |
| **Related** | EngSpec §5, §19 (30-minute idle timeout, replaced here). [ADR-0009](0009-publish-the-reviewed-version.md), [ADR-0027](0027-separate-durable-and-cache-redis.md). `services/tutorial-svc/routers/locks.py`, `frontend/src/stores/builder.ts` |

## Context

A page tree is saved whole. If two people edit the same tutorial, the second save silently overwrites the first. Real-time co-editing would solve that, at a large cost.

## Options considered

1. **Optimistic concurrency.** Anyone can edit; a save is refused if the tree changed since it was loaded, and the user has to merge by hand.
2. **Real-time collaboration** (CRDT or operational transform). Best experience; a large project.
3. **A hard lock.** One editor at a time; others see who holds it.

## Decision

Option 3, as built:

- The lock is the Redis key `lock:tutorial:{id}`, holding `{locked_by_id, locked_by_name, since}`. It is set only if absent (`SET NX`) and expires after 600 seconds.
- The builder takes the lock when it opens, renews it every 5 minutes while open (heartbeat), and releases it when the user leaves, after a save still under way. A renewal that fails for another reason than a lost lock, such as a lost connection, is tried again every 30 seconds.
- Saving a page tree and restoring a version require holding the lock; otherwise the answer is 423.
- An admin can list every lock and force-release one (PRD ADM-5).
- The 10-minute expiry follows the open builder, not the user's activity. It replaces the EngSpec's 30-minute idle timeout.

## Consequences

- No merge screen is needed; a second person sees "locked by …" (PRD BLD-9).
- **A closed tab keeps the lock for up to 10 minutes.** The release on tab close doesn't work: `navigator.sendBeacon` sends a POST with no token to a DELETE route (TAD RISK-25). **Fixed:** the builder sends the DELETE with a `keepalive` fetch, since 2026-12-23 on `pagehide`, which Safari sends too.
- **The lock isn't tied to permission.** Any signed-in user, a reader included, can take the lock on any tutorial and then save versions into it (TAD RISK-3). Fix: acquiring the lock, saving and restoring require the tutorial's author, or an editor or admin.
- **Redis may evict a lock** under memory pressure (`allkeys-lru`), which lets a second editor in (RISK-13, [ADR-0027](0027-separate-durable-and-cache-redis.md)).
- Editors and admins can read a locked tutorial's tree; others get 423.
