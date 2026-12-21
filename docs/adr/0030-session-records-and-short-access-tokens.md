# ADR-0030: Session records, and access tokens of 15 minutes

| | |
|---|---|
| **Status** | Accepted 2026-12-21 |
| **Implementation** | Built 2026-12-21 with roadmap P1-6 |
| **Date** | 2026-12-21 |
| **Deciders** | The product owner |
| **Requirements** | PRD ACC-3; TRD SEC-1 |
| **Related** | [ADR-0005](0005-access-token-in-memory-refresh-token-in-cookie.md) (whose refresh tokens and blocklist this replaces), [ADR-0011](0011-redis-pub-sub-for-websocket-fan-out.md), [ADR-0027](0027-separate-durable-and-cache-redis.md), [ADR-0029](0029-ed25519-token-signing.md) |

## Context

[ADR-0005](0005-access-token-in-memory-refresh-token-in-cookie.md) keeps the access token in memory and the refresh token in an httponly cookie. That stays. This decision is about what the server knows of a sign-in.

What has to be true:

- A session ends at most 30 days after the sign-in, however often it is used.
- An old refresh token used again ends the session.
- A password reset, a role change, a deactivation and "Sign out everywhere" end all of a person's sessions.
- A page reloaded twice, or two tabs opened together, must not sign anyone out. Every page load refreshes, and a reload can lose the answer that held the new cookie.
- Services still check access tokens without a lookup (ADR-0004).

## Options considered

1. **A session record in Redis.** Fast, and expires by itself. But a replaced Redis loses every session, and Redis isn't in the backups.
2. **A session record in MongoDB.** Survives restarts, is backed up, and one atomic update of one document is enough for rotation. A few more reads and one write per refresh, about every 15 minutes per person.
3. **Checking the session in every service on every request.** Ends access at once instead of within 15 minutes; costs a lookup per request, and makes every service depend on it.

For a token sent twice within seconds:

- **Refuse it and let the page retry.** Works for two tabs. After a reload that lost the answer, the retry has the old cookie again, so the person is signed out.
- **Keep the replacement for 30 seconds and hand it out again.** A usable token is stored in plain text.
- **Compute the replacement from the old token**, with a secret kept in the record. The same answer without storing it.

## Decision

Option 2, with the computed replacement, in auth-svc (`utils/sessions.py`).

- **The record.** One document per sign-in in `sessions` ([Data Schema 5.24](../DATA_SCHEMA.md#524-sessions)): the person, hashes of the token's secrets, when it was created and last used, when it expires, and the browser and system in words ("Firefox on Windows"). No full User-Agent and no address.
- **The refresh token** is `<session ID>.<family secret>.<current secret>`, not a JWT.
  - The family secret stays the same for the whole session. It shows that the sender once held a real token, so a made-up token, or the session ID alone, can't end a session.
  - The current secret changes at each refresh, by one `find_one_and_update` that expects the old one. Of several refreshes at the same moment, one changes it.
- **Replay.** The right family secret with any other secret than the current one ends the session, for whoever holds the newest token too. The exception is the secret replaced last, for 30 seconds: the server computes the same replacement again (HMAC-SHA-256 of the old secret with the record's salt). That is the one valid token anyway, so no second chain starts. Someone who copied a token and uses it within those seconds is found out when both sides have refreshed again.
- **Limits.** 30 days after the sign-in, and 7 days without a refresh (`REFRESH_TOKEN_EXPIRE_DAYS`, as before). The cookie's `Max-Age` is what is left.
- **Access tokens** last 15 minutes and carry the session's ID as `sid`. Services don't look the session up: 15 minutes is the most an ended session's access token can still do. The lifetime isn't read from `.env` any more.
- **What ends sessions.** Sign-out ends one. A password reset, `POST /auth/logout-all`, a role change, a deactivation and a deletion end all of the person's. auth-svc does the first three and user-svc the others, both through `techlearn_common.sessions.end_sessions`. user-svc writes to auth-svc's collection directly, not by an event: if Kafka is down an event waits, and ending a session shouldn't.
- **WebSockets.** Ending a session publishes `session.ended`. tutorial-svc closes the sockets opened with a ticket of that session, in every worker, with code `4401`. A socket is also refused when its session has already ended, because an access token can get a ticket for some minutes longer, and closed when the session's 30 days are over. If Kafka is down, the sockets close when the event arrives.
- **The web app** renews the access token shortly before it expires, once for all waiting requests, with tabs taking turns (Web Locks). It signs out only when the server says the session is over, not when the server can't be reached.

## Consequences

- A copied refresh token is found when both sides have used it, and is worth at most 30 days.
- An access token can't be taken back. After a role change or a deactivation it works for up to 15 minutes.
- Changing a person's role signs them out everywhere, in the middle of their work if they are working. The builder keeps unsaved work in the browser.
- The Redis blocklist is gone; its last keys expire by themselves within 7 days.
- Restoring a backup brings back the sessions of that moment, and sessions ended since the backup are open again. After a restore, delete the documents in `sessions`; everyone signs in again.
- `sessions` is ready for a list of a person's devices with a sign-out for each; that isn't built.
- There is no route to change a password while signed in. When it is built, it must call `end_all_sessions`.
