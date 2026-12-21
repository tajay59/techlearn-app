# auth-svc

Sign-in, token refresh, sign-out and `/me`; sign-up with an 8-digit e-mail code; password reset with a code; accepting an invitation; rate limits and account lockout. Part of [TechLearn](../../README.md).

| | |
|---|---|
| **Port** | 8001, inside the Docker network only |
| **Routes** | `/api/v1/auth/*`. Kong gives sign-in, sign-up and password reset their own, stricter rate limits |
| **Owns** | No collection of its own. Reads and writes [`users`](../../docs/DATA_SCHEMA.md#53-users) (sign-up, passwords, last sign-in); reads `open_registration` from [`platform_settings`](../../docs/DATA_SCHEMA.md#512-platform_settings) |
| **Redis** | The durable instance: sign-in rate limits and failures, pending sign-ups, codes and their attempt counters, reset tokens, the refresh-token blocklist ([Data Schema, section 7](../../docs/DATA_SCHEMA.md#7-redis-keys)) |
| **Kafka** | Publishes `email.otp`, `email.account_notice`, `user.created` |
| **Documents** | TAD · [OpenAPI](../../docs/api/auth-svc.openapi.yaml) · [Data Schema](../../docs/DATA_SCHEMA.md) · Security model |

## Worth knowing

- Access tokens are HS256 JWTs signed with `SECRET_KEY`, returned in the response body. The refresh token is an httponly, `SameSite=strict` cookie, rotated on each use; the old one goes on the blocklist. Ed25519 signing in this service only, session records and 15-minute access tokens are planned (Security SD-1, SD-9; roadmap P1-6, P1-7).
- Passwords are hashed with bcrypt (12 rounds) until Argon2id replaces it (roadmap P1-9).
- It sends no e-mail itself: it publishes `email.otp`, and notif-svc sends it ([ADR-0017](../../docs/adr/0017-account-email-through-notif-svc.md)). `utils/email.py` is unused.
- **All of this service is on the security-critical list**: run `/security-review` on every change ([CONTRIBUTING, CC-12](../../docs/CONTRIBUTING.md#17-defaults-chosen-while-writing)).

## Run and test

```sh
docker compose up -d --build auth-svc      # rebuild and restart after a change (nothing reloads on its own)
docker compose logs -f auth-svc
docker compose exec auth-svc python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8001/api/v1/health').read().decode())"

cd services/auth-svc
uv sync --frozen                                   # installs exactly what uv.lock pins
uv run --frozen python -m pytest ../../tests/service_smoke -q
```

Its own tests go in `tests/` in this folder ([Test Strategy, section 4.1](../../docs/TEST_STRATEGY.md#41-unit-and-api-tests-in-the-services)); CI runs them when the folder exists. Dependencies are listed in `pyproject.toml`; after changing them, run `uv lock` here and commit both files.

## Before changing it

- The MongoDB connection comes from the shared package `libs/techlearn-common` ([ADR-0028](../../docs/adr/0028-shared-python-package.md)), configured in `db/mongodb.py`; a change there reaches every service. `kafka/producer.py` is still copied into every service that publishes: a fix to one goes into every copy, in the same pull request ([CONTRIBUTING, section 5.8](../../docs/CONTRIBUTING.md#58-code-copied-into-every-service)).
- A new path prefix needs a route in `kong/kong.yml`, with all its HTTP methods ([section 5.3](../../docs/CONTRIBUTING.md#53-routes-and-the-api)).
- A change to a route, event or collection updates its document in the same pull request ([section 9](../../docs/CONTRIBUTING.md#9-documentation-in-every-pull-request)).
- The Python rules are in [CONTRIBUTING, section 5](../../docs/CONTRIBUTING.md#5-python-standards).
