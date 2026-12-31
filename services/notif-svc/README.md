# notif-svc

Sends account e-mails (sign-up codes, new accounts, invitations, notices about the account such as changes to two-step sign-in) over SMTP with fastapi-mail ([ADR-0017](../../docs/adr/0017-account-email-through-notif-svc.md)). Part of [TechLearn](../../README.md).

| | |
|---|---|
| **Port** | 8008, inside the Docker network only |
| **Routes** | None through Kong; only `GET /api/v1/health` inside the network |
| **Owns** | [`email_logs`](../../docs/DATA_SCHEMA.md#516-email_logs): the type, recipient and outcome of each send, never its content |
| **Redis** | None |
| **Kafka** | Consumes `email.otp`, `email.account_notice`, `email.user_invited`, and `user.deleted` (deletes the records of e-mails to the address, and those still queued) |
| **Documents** | TAD · [OpenAPI](../../docs/api/notif-svc.openapi.yaml) · [Data Schema](../../docs/DATA_SCHEMA.md) · Security model |

## Worth knowing

- **Always one uvicorn worker**, so each e-mail event is handled once.
- It connects with STARTTLS, a username and password, and certificate checks, always. To receive e-mails on a local stack, put a real SMTP account in `.env` ([root README](../../README.md#e-mail-on-a-local-stack)).
- Links in e-mails start with `PUBLIC_BASE_URL`.
- Every e-mail has the look of `template.py` ([Design Brief 11.4](../../docs/DESIGN_BRIEF.md#114-e-mails)): `handlers.py` only says what is in it. The buttons take the brand colour set on the Theme page, read from `platform_settings` when the e-mail is sent. Nothing in an e-mail is loaded from the web.

## Run and test

```sh
docker compose up -d --build notif-svc      # rebuild and restart after a change (nothing reloads on its own)
docker compose logs -f notif-svc
docker compose exec notif-svc python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8008/api/v1/health').read().decode())"

cd services/notif-svc
uv sync --frozen                                   # installs exactly what uv.lock pins
uv run --frozen python -m pytest ../../tests/service_smoke -q
```

Its own tests go in `tests/` in this folder ([Test Strategy, section 4.1](../../docs/TEST_STRATEGY.md#41-unit-and-api-tests-in-the-services)); CI runs them when the folder exists. Dependencies are listed in `pyproject.toml`; after changing them, run `uv lock` here and commit both files.

## Before changing it

- The MongoDB connection, the Kafka consumer, logging, the security headers and the health endpoint come from the shared package `libs/techlearn-common` ([ADR-0028](../../docs/adr/0028-shared-python-package.md)), configured in `db/mongodb.py`, `kafka/consumer.py` and `main.py`; a change there reaches every service.
- A new path prefix needs a route in `kong/kong.yml`, with all its HTTP methods ([section 5.3](../../docs/CONTRIBUTING.md#53-routes-and-the-api)).
- A change to a route, event or collection updates its document in the same pull request ([section 9](../../docs/CONTRIBUTING.md#9-documentation-in-every-pull-request)).
- The Python rules are in [CONTRIBUTING, section 5](../../docs/CONTRIBUTING.md#5-python-standards).
