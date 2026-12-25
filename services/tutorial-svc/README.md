# tutorial-svc

Tutorials and their page trees; versions, compare and restore; editing locks; the review and publishing workflow; tracks; reading progress, quiz, flashcard and procedure progress; votes in polls; in-app notifications; the audit log; admin analytics; the `/ws/notifications` and `/ws/mqtt` WebSockets. Part of [TechLearn](../../README.md).

| | |
|---|---|
| **Port** | 8003, inside the Docker network only |
| **Routes** | `/api/v1/tutorials/*`, `/api/v1/progress/*`, `/api/v1/notifications/*`, `/api/v1/tracks`, `/api/v1/series/*`, `/api/v1/audit-log` through Kong; the two WebSockets straight from nginx |
| **Owns** | [`tutorials`](../../docs/DATA_SCHEMA.md#54-tutorials), [`versions`](../../docs/DATA_SCHEMA.md#55-versions), [`tracks`](../../docs/DATA_SCHEMA.md#56-tracks), [`progress`](../../docs/DATA_SCHEMA.md#57-progress), [`notifications`](../../docs/DATA_SCHEMA.md#58-notifications), [`poll_votes`](../../docs/DATA_SCHEMA.md#519-poll_votes-decision-d-7), [`series`, `series_versions`](../../docs/DATA_SCHEMA.md#520-series-and-series_versions), [`audit_log`](../../docs/DATA_SCHEMA.md#518-audit_log), [`scheduled_jobs`](../../docs/DATA_SCHEMA.md#525-scheduled_jobs) |
| **Redis** | Editing locks, caches of published tutorials and categories, and pub/sub for notifications and live MQTT data |
| **Kafka** | Publishes `tutorial.saved`, `tutorial.submitted`, `tutorial.approved`, `tutorial.published`, `tutorial.unpublished`. Consumes the workflow events, `asset.ready` and `asset.failed`, which it turns into notifications, `user.deleted` (deletes the person's progress, votes and notifications, releases their locks) and `session.ended` (closes WebSockets) |
| **Documents** | TAD · [OpenAPI](../../docs/api/tutorial-svc.openapi.yaml) · [Data Schema](../../docs/DATA_SCHEMA.md) · Security model |

## Worth knowing

- **The publishing workflow** is a state machine in `routers/publishing.py` (`VALID_TRANSITIONS`, `ROLE_PERMISSIONS`): `draft → in_review → approved → published`. Approval and publishing act on pinned versions, never on the latest save ([ADR-0009](../../docs/adr/0009-publish-the-reviewed-version.md)).
- **Page trees** are checked on save by `models/page_tree.py`. A block type missing from `KNOWN_BLOCK_TYPES` is refused with 422 ([CONTRIBUTING, section 7](../../docs/CONTRIBUTING.md#7-adding-a-block-type)).
- uvicorn runs with `--ws wsproto` for the WebSockets. Sockets check `Origin` against `WS_ALLOWED_ORIGINS`.
- In development its source is mounted into the container, but nothing reloads: run `docker compose restart tutorial-svc` after a change.
- At start-up it creates its collections' indexes (`db/indexes.py`), and adds the six default tracks if there are none at all.
- **Old versions are deleted for good every night** (`utils/retention.py`), at 04:00 UTC, by one worker. Named, reviewed, approved and published versions stay for ever, and the 50 newest others. Code that points a tutorial or series at a version pins it first, with `retention.pin`.
- **The audit log** has entries from every service, written with `techlearn_common.audit`. A new workflow action or admin action needs its name there, and a call to `record` after its own write.
- **Series** (`routers/series.py`, rules in `utils/series.py`) reuse the tutorial workflow's states and roles. A tutorial's `series_id` is set by a conditional update, so it is in one series at most; saves are refused with 409 when someone saved first. Publishing a series copies its snapshot into `series.listing`, which the public routes and search read.
- The publishing workflow, the series workflow (`routers/series.py`), `utils/access.py` and `websockets/` are on the security-critical list: run `/security-review` when they change.

## Run and test

```sh
docker compose up -d --build tutorial-svc      # rebuild and restart after a change (nothing reloads on its own)
docker compose logs -f tutorial-svc
docker compose exec tutorial-svc python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8003/api/v1/health').read().decode())"

cd services/tutorial-svc
uv sync --frozen                                   # installs exactly what uv.lock pins
uv run --frozen python -m pytest ../../tests/service_smoke -q
```

Its own tests go in `tests/` in this folder ([Test Strategy, section 4.1](../../docs/TEST_STRATEGY.md#41-unit-and-api-tests-in-the-services)); CI runs them when the folder exists. Dependencies are listed in `pyproject.toml`; after changing them, run `uv lock` here and commit both files.

## Before changing it

- The token check, the MongoDB connection, the Kafka producer and consumer, logging, the security headers and the health endpoint come from the shared package `libs/techlearn-common` ([ADR-0028](../../docs/adr/0028-shared-python-package.md)), configured in `utils/auth.py`, `db/mongodb.py`, `kafka/producer.py` and `kafka/consumer.py` (with this service's topics); a change there reaches every service.
- A new path prefix needs a route in `kong/kong.yml`, with all its HTTP methods ([section 5.3](../../docs/CONTRIBUTING.md#53-routes-and-the-api)).
- A change to a route, event or collection updates its document in the same pull request ([section 9](../../docs/CONTRIBUTING.md#9-documentation-in-every-pull-request)).
- The Python rules are in [CONTRIBUTING, section 5](../../docs/CONTRIBUTING.md#5-python-standards).
