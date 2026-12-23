# mqtt-svc

Admin management of external MQTT brokers (with a connection test), and a subscriber that follows the topics tutorials use on every active broker and feeds their values to Redis ([ADR-0012](../../docs/adr/0012-mqtt-svc-subscribes-to-external-brokers.md)); admin views of topics and the latest values. Part of [TechLearn](../../README.md).

| | |
|---|---|
| **Port** | 8007, inside the Docker network only |
| **Routes** | `/api/v1/mqtt/brokers/*` (signed in; changes by admins only), `/api/v1/mqtt/latest` (public) |
| **Owns** | [`mqtt_brokers`](../../docs/DATA_SCHEMA.md#514-mqtt_brokers); reads `tutorials` and `versions` for the topics in use |
| **Redis** | The cache instance only: the latest value per topic, a recent-message tail, bridge state, the subscriber's leader key; publishes `mqtt:{broker_id}:{topic}`, which tutorial-svc's `/ws/mqtt` passes to browsers |
| **Kafka** | None |
| **Documents** | TAD · [OpenAPI](../../docs/api/mqtt-svc.openapi.yaml) · [Data Schema](../../docs/DATA_SCHEMA.md) · Security model |

## Worth knowing

- **`FERNET_KEY` is required**: broker passwords are encrypted with it, and the service refuses to start without a valid key.
- The subscriber runs in one worker at a time, whichever holds the Redis key `mqtt:subscriber:leader`. It connects to `mqtts://` brokers over TLS with certificate checks.
- It subscribes only to the topics in use, never to `#` (Security SD-2): those of live blocks in tutorials that aren't archived, and those an author opened in the last 6 hours. tutorial-svc raises the Redis key `mqtt:topics:rev` when they may have changed. A broker without any is `idle` and isn't connected to.
- It connects out to addresses admins type in, and anonymous readers can read live values. Both are being restricted (Security SC-11, SD-2; roadmap P1-11, P1-12). This service is on the security-critical list: run `/security-review` when it changes.

## Run and test

```sh
docker compose up -d --build mqtt-svc      # rebuild and restart after a change (nothing reloads on its own)
docker compose logs -f mqtt-svc
docker compose exec mqtt-svc python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8007/api/v1/health').read().decode())"

cd services/mqtt-svc
uv sync --frozen                                   # installs exactly what uv.lock pins
uv run --frozen python -m pytest ../../tests/service_smoke -q
```

Its own tests go in `tests/` in this folder ([Test Strategy, section 4.1](../../docs/TEST_STRATEGY.md#41-unit-and-api-tests-in-the-services)); CI runs them. Those in `tests/api/` need the test MongoDB and Redis ([CONTRIBUTING, section 4.5](../../docs/CONTRIBUTING.md#45-checks)) and are skipped without them. Dependencies are listed in `pyproject.toml`; after changing them, run `uv lock` here and commit both files.

## Before changing it

- The token check, the MongoDB connection, logging, the security headers and the health endpoint come from the shared package `libs/techlearn-common` ([ADR-0028](../../docs/adr/0028-shared-python-package.md)); a change there reaches every service. `utils/auth.py` and `db/mongodb.py` only configure it.
- A new path prefix needs a route in `kong/kong.yml`, with all its HTTP methods ([section 5.3](../../docs/CONTRIBUTING.md#53-routes-and-the-api)).
- A change to a route, event or collection updates its document in the same pull request ([section 9](../../docs/CONTRIBUTING.md#9-documentation-in-every-pull-request)).
- The Python rules are in [CONTRIBUTING, section 5](../../docs/CONTRIBUTING.md#5-python-standards).
