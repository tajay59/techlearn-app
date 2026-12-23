# auth-svc

Sign-in (with a second step for admins, editors and whoever turns it on), token refresh, sign-out and `/me`; sign-up with an 8-digit e-mail code; password reset with a code; accepting an invitation; two-step sign-in with an authenticator app and recovery codes; rate limits and account lockout. Part of [TechLearn](../../README.md).

| | |
|---|---|
| **Port** | 8001, inside the Docker network only |
| **Routes** | `/api/v1/auth/*`. Kong gives sign-in, sign-up and password reset their own, stricter rate limits |
| **Owns** | [`sessions`](../../docs/DATA_SCHEMA.md#524-sessions), one record per sign-in. Reads and writes [`users`](../../docs/DATA_SCHEMA.md#53-users) (sign-up, passwords, last sign-in, `mfa`); reads `open_registration` from [`platform_settings`](../../docs/DATA_SCHEMA.md#512-platform_settings) |
| **Redis** | The durable instance: sign-in rate limits and failures, pending sign-ups, codes and their attempt counters, reset tokens, two-step sign-in challenges and wrong-code counters ([Data Schema, section 7](../../docs/DATA_SCHEMA.md#7-redis-keys)) |
| **Kafka** | Publishes `session.ended`, `email.otp`, `email.account_notice`, `user.created` |
| **Documents** | TAD · [OpenAPI](../../docs/api/auth-svc.openapi.yaml) · [Data Schema](../../docs/DATA_SCHEMA.md) · Security model |

## Worth knowing

- Access tokens are JWTs signed with Ed25519, returned in the response body. Only this service has the private key (`TOKEN_SIGNING_KEY`, made with `scripts/ops/gen-token-keys.sh`); the others check tokens with the public key ([ADR-0029](../../docs/adr/0029-ed25519-token-signing.md)). They last 15 minutes.
- Each sign-in is a record in `sessions` (`utils/sessions.py`, [ADR-0030](../../docs/adr/0030-session-records-and-short-access-tokens.md)). The refresh token is an opaque value in an httponly, `SameSite=strict` cookie, replaced on each use; an old one used again ends the session. Anything that must sign a person out everywhere calls `end_all_sessions`.
- **Two-step sign-in** ([ADR-0031](../../docs/adr/0031-second-factor-for-admins-and-editors.md)). Admins and editors must have it. A right password then gives a challenge in Redis, not a session; `utils/sign_in.py` is the one place that starts a session after a password, and refuses to skip the second step. The app's secret is encrypted with `MFA_ENCRYPTION_KEY`, which only this service has (`scripts/ops/gen-mfa-key.sh`); recovery codes are Argon2id hashes.
- **The last admin locked out** (phone and recovery codes lost, no other admin to reset it), on the server:

  ```sh
  docker compose exec auth-svc python reset_second_factor.py admin@example.com
  ```

  It asks first, removes the second factor, signs the person out everywhere and e-mails them. They sign in with their password and set up a new app.
- Passwords are hashed with bcrypt (12 rounds) until Argon2id replaces it (roadmap P1-9).
- It sends no e-mail itself: it publishes `email.otp` and `email.account_notice`, and notif-svc sends it ([ADR-0017](../../docs/adr/0017-account-email-through-notif-svc.md)). `utils/email.py` is unused.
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

- The MongoDB connection, the Kafka producer, logging, the security headers and the health endpoint come from the shared package `libs/techlearn-common` ([ADR-0028](../../docs/adr/0028-shared-python-package.md)), configured in `db/mongodb.py` and `kafka/producer.py` (with this service's topics); a change there reaches every service.
- A new path prefix needs a route in `kong/kong.yml`, with all its HTTP methods ([section 5.3](../../docs/CONTRIBUTING.md#53-routes-and-the-api)).
- A change to a route, event or collection updates its document in the same pull request ([section 9](../../docs/CONTRIBUTING.md#9-documentation-in-every-pull-request)).
- The Python rules are in [CONTRIBUTING, section 5](../../docs/CONTRIBUTING.md#5-python-standards).
