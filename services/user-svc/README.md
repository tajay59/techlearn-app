# user-svc

Users for admins (list, create, edit, deactivate, delete) and invitations; each person's own profile and editor preferences. Part of [TechLearn](../../README.md).

| | |
|---|---|
| **Port** | 8002, inside the Docker network only |
| **Routes** | `/api/v1/users/*` |
| **Owns** | [`users`](../../docs/DATA_SCHEMA.md#53-users) |
| **Redis** | None |
| **Kafka** | Publishes `user.invited`, `user.updated`, `user.deleted`, `email.user_invited`. Consumes nothing |
| **Documents** | TAD · [OpenAPI](../../docs/api/user-svc.openapi.yaml) · [Data Schema](../../docs/DATA_SCHEMA.md) · Security model |

## Worth knowing

- **A deleted account leaves a minimal record** (`utils/erasure.py`): the ID, the name and two dates, so that bylines keep a name. Everything else is erased, here and in the other services. A deletion that was interrupted is finished at the next start.
- **Most of the database's indexes are created here at start-up** (`db/indexes.py`): for `users`, `tutorials` (including the weighted text index), `versions`, `assets`, `progress`, `analytics_events` (2-year expiry), `notifications` (12 months), `email_logs` (90 days) and `mqtt_brokers`. The code must stay safe when two workers run it at once.
- An invitation creates an inactive user and e-mails a link valid for `INVITE_VALID_DAYS` (7). Only a hash of the link's token is stored. auth-svc's `/api/v1/auth/invite/accept` sets the password and activates the account.
- `users.mfa` belongs to auth-svc ([ADR-0031](../../docs/adr/0031-second-factor-for-admins-and-editors.md)). The user API returns only `second_factor`, whether there is one; never the secret or the recovery codes.

## Run and test

```sh
docker compose up -d --build user-svc      # rebuild and restart after a change (nothing reloads on its own)
docker compose logs -f user-svc
docker compose exec user-svc python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8002/api/v1/health').read().decode())"

cd services/user-svc
uv sync --frozen                                   # installs exactly what uv.lock pins
uv run --frozen python -m pytest ../../tests/service_smoke -q
```

Its own tests go in `tests/` in this folder ([Test Strategy, section 4.1](../../docs/TEST_STRATEGY.md#41-unit-and-api-tests-in-the-services)); CI runs them when the folder exists. Dependencies are listed in `pyproject.toml`; after changing them, run `uv lock` here and commit both files.

## Before changing it

- The token check, the MongoDB connection, the Kafka producer, logging, the security headers and the health endpoint come from the shared package `libs/techlearn-common` ([ADR-0028](../../docs/adr/0028-shared-python-package.md)), configured in `utils/auth.py`, `db/mongodb.py` and `kafka/producer.py` (with this service's topics); a change there reaches every service.
- A new path prefix needs a route in `kong/kong.yml`, with all its HTTP methods ([section 5.3](../../docs/CONTRIBUTING.md#53-routes-and-the-api)).
- A change to a route, event or collection updates its document in the same pull request ([section 9](../../docs/CONTRIBUTING.md#9-documentation-in-every-pull-request)).
- The Python rules are in [CONTRIBUTING, section 5](../../docs/CONTRIBUTING.md#5-python-standards).
