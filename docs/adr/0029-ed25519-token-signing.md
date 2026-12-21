# ADR-0029: Access tokens signed with Ed25519, by auth-svc only

| | |
|---|---|
| **Status** | Proposed 2026-12-21 |
| **Implementation** | Built 2026-12-21 with roadmap P1-7 |
| **Date** | 2026-12-21 |
| **Deciders** | The product owner |
| **Requirements** | TRD SEC-1, SEC-5; TAD RISK-8 |
| **Related** | [ADR-0004](0004-nginx-and-kong-in-front-services-check-tokens.md), [ADR-0005](0005-access-token-in-memory-refresh-token-in-cookie.md) (whose signing this replaces), [ADR-0028](0028-shared-python-package.md), [ADR-0030](0030-session-records-and-short-access-tokens.md) |

## Context

Every service checks the access token itself ([ADR-0004](0004-nginx-and-kong-in-front-services-check-tokens.md)). With HS256, the key that checks a token is the key that signs one, so every service that checks tokens, and the video worker that parses uploads, held a key that could issue a token for any role. Only auth-svc has a reason to sign.

Forces:

- Each service has to check a token without calling another service.
- Keys have to be replaceable without signing everyone out.
- The keys have to fit in `.env`, which is how settings reach the containers today: one line per value.
- A public key must never work as an HMAC secret. That is how tokens are forged when a service accepts both HS256 and a public-key algorithm.

## Options considered

1. **Keep HS256, with a separate key per service.** auth-svc would sign one token per service, or one token per service would have to be requested. More moving parts, and every service still holds a signing key for its own audience.
2. **RS256.** Widely supported. Keys of 2048 bits or more don't fit on one short line, and signing is slower.
3. **EdDSA with Ed25519.** 32-byte keys that fit in one variable, fast signing and checking, one parameter set, supported by PyJWT with `cryptography` (already used by mqtt-svc). Decided for the project in the security model.
4. **A JWKS endpoint** in auth-svc that services fetch. Needed when third parties check tokens; here it would make every service depend on auth-svc being up, for a key that changes rarely.

## Decision

Option 3.

- **Keys.** An Ed25519 pair, each key as base64url of its 32 raw bytes. `scripts/ops/gen-token-keys.sh .env` makes one with OpenSSL and writes both lines.
  - `TOKEN_SIGNING_KEY`, the private key: only auth-svc gets it (`docker-compose.yml`).
  - `TOKEN_PUBLIC_KEYS`, one or more public keys, comma-separated: every service that checks tokens gets it, and nothing else that could sign. The Celery worker shares asset-svc's settings, so it gets only the public key.
  - Services refuse to start without a valid key. There is no built-in default, so a missing variable can't fall back to a key that others know.
- **Key IDs.** Every token names its key in the `kid` header. The ID is the first 16 characters of the base64url SHA-256 of the raw public key, computed on both sides, so nothing has to be configured or kept in step.
- **Checking.** `techlearn_common.auth.AccessTokenVerifier` accepts only `alg: EdDSA`, looks the key up by `kid`, and refuses an unknown key ID. HS256, `none` and every other algorithm are refused before any key is used. `exp`, `sub`, `role` and `type: "access"` are still required.
- **Changing from HS256.** There is no transition period in which both are accepted: accepting HS256 for one more release would keep the shared key on every service for that release. Everyone signs in once after the upgrade. The refresh cookies from before it are HS256 tokens too, and session records ([ADR-0030](0030-session-records-and-short-access-tokens.md)) don't know them. `SECRET_KEY` is no longer read by anything.

### Changing the token signing key

Without signing anyone out:

1. Make a new pair: `scripts/ops/gen-token-keys.sh` prints it.
2. Add the new public key to `TOKEN_PUBLIC_KEYS`, after the old one and a comma, and restart every service that checks tokens (`docker compose ... up -d`). Tokens from either key now pass.
3. Set `TOKEN_SIGNING_KEY` to the new private key and restart auth-svc. New tokens carry the new `kid`.
4. After 15 minutes, the lifetime of an access token, remove the old public key from `TOKEN_PUBLIC_KEYS` and restart again.

If a private key leaks, skip step 2's overlap: put only the new pair in place and restart. Access tokens signed with the old key stop working at once, and pages get new ones through the refresh cookie. Refresh tokens don't depend on this key (ADR-0030).

## Consequences

- A leak of any other service's settings no longer lets anyone issue a token.
- `cryptography` is a dependency of every service that checks tokens, through the package's `auth` extra.
- Tests, the OpenAPI export and the load-test seed sign with a throwaway pair. The load-test seed runs in auth-svc, the only container that can sign.
- One more secret on the server to back up and to keep out of logs. Losing it costs nothing but a new pair: tokens last 15 minutes.
- If a partner ever needs to check TechLearn's tokens, a JWKS endpoint can publish the same public keys.
