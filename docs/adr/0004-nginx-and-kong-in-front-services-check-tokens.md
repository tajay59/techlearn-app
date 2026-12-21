# ADR-0004: nginx and a DB-less Kong in front; each service checks tokens itself

| | |
|---|---|
| **Status** | Accepted |
| **Implementation** | Built |
| **Date** | Decided during the build, before 2026-12-15; recorded 2026-12-15 |
| **Deciders** | tajay59 |
| **Requirements** | TRD SEC-3 |
| **Related** | EngSpec §25.2. [ADR-0005](0005-access-token-in-memory-refresh-token-in-cookie.md), [ADR-0011](0011-redis-pub-sub-for-websocket-fan-out.md). `nginx/nginx.conf`, `kong/kong.yml`. TAD section 5 |

## Context

The browser should talk to one origin for the app, the API, uploaded media and the WebSockets. With nine services ([ADR-0002](0002-services-by-domain-with-kafka-events.md)), something has to send `/api/v1/<prefix>` to the right container. Login, sign-up and password reset need rate limits against guessing and e-mail flooding.

`kong/docker-entrypoint.sh` still substitutes `SECRET_KEY` into `kong.yml` and prints part of a `secret:` line. That is a trace of an earlier design in which Kong's JWT plugin checked tokens; `kong.yml` no longer contains a secret.

## Options considered

Routing:
1. **nginx only**, one `location` per prefix. One component less, but rate limiting per route and per header is awkward.
2. **Kong, DB-less**, from a declarative file. Per-route rate limits with a shared Redis counter; the route table is one reviewable file.
3. **Traefik** with Compose labels. Routes live next to each service, but rate limits are weaker.

Token checking:
1. **At the gateway** (Kong's JWT plugin), passing the claims on in headers. One place to check; services trust headers, so they must never be reachable around the gateway.
2. **In every service.** No trust in headers; each service needs the signing key.
3. **Both.**

## Decision

As built:

- **nginx** (in the `frontend` image) is the only container that publishes a port. It serves the SPA with history-mode fallback, sends `/api/` and `/media/` to Kong, and sends WebSockets straight to their services: `/ws/mqtt` and `/ws/notifications` to `tutorial-svc`, `/ws/mqtt-broker/` to Mosquitto. It resolves upstream names per request through Docker's DNS, so it starts even if a service isn't up yet (PR #13).
- **Kong 3.9, DB-less**, reads `kong/kong.yml`. Routes are regular-expression path prefixes (`~/api/v1/...`; the `~` avoids Kong 3's 307 redirects) with a list of HTTP methods. Rate limits are set per route, counted in Redis (TAD section 5.2).
- **Kong does not check tokens.** Each service decodes the Bearer token itself with auth-svc's public key ([ADR-0029](0029-ed25519-token-signing.md); before that, with a shared `SECRET_KEY`) (`utils/auth.py`, `get_current_user`) and checks roles inline in each route.

## Consequences

- Kong's configuration is a file in git, reviewed like code, and needs no database.
- **A route missing from `kong.yml` fails only in production-like setups.** The service works when called directly; through Kong it answers `404 no Route matched`. Two such gaps exist: `/api/v1/tracks` (TAD RISK-1, confirmed in production) and `PATCH /api/v1/assets/{id}` (RISK-2). The stack smoke test should call one route per prefix and method.
- **Every service held `SECRET_KEY`** until [ADR-0029](0029-ed25519-token-signing.md), so a compromised service could mint a token for any role; now only auth-svc can sign. Token checks are copied code, and a flaw in one copy (RISK-8) has to be fixed in nine places.
- A request makes two proxy hops (nginx, then Kong), and Kong costs 256 MB on the shared server.
- `GET /api/v1/health`, `/docs` and `/openapi.json` are not routed, so they can only be reached inside the Docker network (RISK-18).
- WebSockets bypass Kong, so Kong's rate limits don't apply to them.
- To do: remove the `SECRET_KEY` substitution and the debug line from `kong/docker-entrypoint.sh`, and the `SECRET_KEY` variable from the Kong service.
