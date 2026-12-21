# ADR-0005: Access token in memory, refresh token in an httponly cookie

| | |
|---|---|
| **Status** | Accepted. Its signing is replaced by [ADR-0029](0029-ed25519-token-signing.md), and its refresh tokens, blocklist and 60 minutes by [ADR-0030](0030-session-records-and-short-access-tokens.md), once accepted |
| **Implementation** | Built |
| **Date** | Decided during the build, before 2026-12-15; recorded 2026-12-15 |
| **Deciders** | tajay59 |
| **Requirements** | PRD ACC-3; TRD SEC-1, SEC-9 |
| **Related** | EngSpec §22.1. [ADR-0004](0004-nginx-and-kong-in-front-services-check-tokens.md), [ADR-0010](0010-sandboxed-iframes-for-simulations-and-embeds.md), [ADR-0027](0027-separate-durable-and-cache-redis.md). TAD sections 9.2 and 10.1 |

## Context

The SPA and the API share an origin. Users should stay signed in across visits without the browser holding a long-lived credential that scripts can read: tutorials contain third-party simulations and author-written HTML ([ADR-0010](0010-sandboxed-iframes-for-simulations-and-embeds.md)), so cross-site scripting has to be assumed possible. Every service checks tokens itself ([ADR-0004](0004-nginx-and-kong-in-front-services-check-tokens.md)), so tokens must be verifiable without a lookup.

## Options considered

1. **Session cookie with server-side sessions in Redis.** Revocable at once; each service would need to look the session up.
2. **A JWT in `localStorage`.** Simple; any script on the page can steal it.
3. **A short-lived access token held in memory, and a refresh token in an httponly cookie.** Scripts can't read the refresh token; the access token is lost on reload and recovered silently.

## Decision

Option 3, as built:

- `auth-svc` issues HS256 JWTs signed with `SECRET_KEY`.
- **Access token**: valid 60 minutes; claims `sub`, `role`, `type: "access"`, `iss`. Returned in the response body, held only in the Pinia store (`stores/auth.ts`), and sent as `Authorization: Bearer`.
- **Refresh token**: valid 7 days; claims `sub`, `type: "refresh"`. Set as the `refresh_token` cookie: httponly, `Secure`, `SameSite=Strict`. Each refresh issues a new one and blocklists the old one in Redis (`blocklist:{token}`) for the rest of its lifetime. Logout blocklists it too.
- The SPA refreshes silently on the first navigation (`auth.init()` in the router guard), and once more on any 401 before retrying the request (`composables/useApi.ts`).
- Browsers can't set headers on a WebSocket, so `/ws/notifications` and `/ws/mqtt` take the access token as the `token` query parameter. The upload progress stream (SSE) uses a one-time token kept 30 seconds in Redis.

## Consequences

- Scripts on the page can't read the refresh token. `SameSite=Strict`, plus the API's need for a Bearer header, blocks cross-site request forgery.
- **Access tokens can't be revoked.** A role change or a deactivated account takes effect at the next refresh, up to 60 minutes later.
- **Revocation depends on Redis keeping the blocklist.** Redis runs with `allkeys-lru`, so under memory pressure an entry can be evicted and the revoked token works again (TAD RISK-13, [ADR-0027](0027-separate-durable-and-cache-redis.md)).
- **No reuse detection.** If a refresh token is stolen and used first by the thief, the real user's next refresh fails and they are signed out, while the thief keeps a valid chain.
- **Services don't check `type`**, so a refresh token is accepted as a Bearer token, with the default role `learner` (TAD RISK-8). Fix: reject anything but `type: "access"` in every `utils/auth.py` and in the WebSocket check.
- Tokens in WebSocket URLs are written to nginx access logs, TechLearn's and the edge's (RISK-12).
- One signing key for everything: rotating `SECRET_KEY` signs everyone out.
- Admins and editors confirm sign-in with an authenticator code, and no token is issued until they do (TRD SEC-9, [ADR-0031](0031-second-factor-for-admins-and-editors.md)).
