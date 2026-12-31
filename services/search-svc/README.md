# search-svc

`GET /api/v1/search` over published tutorials, and keeping each tutorial's `search_text` up to date ([ADR-0016](../../docs/adr/0016-search-with-mongodb-text-index.md)). Part of [TechLearn](../../README.md).

| | |
|---|---|
| **Port** | 8006, inside the Docker network only |
| **Routes** | `/api/v1/search` |
| **Owns** | No collection of its own. Writes `search_text` in [`tutorials`](../../docs/DATA_SCHEMA.md#54-tutorials); reads [`versions`](../../docs/DATA_SCHEMA.md#55-versions) and `series.listing` ([5.20](../../docs/DATA_SCHEMA.md#520-series-and-series_versions)) |
| **Redis** | None |
| **Kafka** | Consumes `tutorial.saved` and `tutorial.published` |
| **Documents** | TAD · [OpenAPI](../../docs/api/search-svc.openapi.yaml) · [Data Schema](../../docs/DATA_SCHEMA.md) · Security model |

## Worth knowing

- The text comes from the block props listed in `TEXT_BEARING_PROPS` (`kafka/extract.py`). **A new block type that holds text must be added there**, or its text can't be found (PRD READ-4; roadmap P2-17).
- Search uses MongoDB's text index on `tutorials`, created by tutorial-svc. Published series come from the `series_text` index on `series`, created by tutorial-svc: up to six, on the first page only, none when a tag is chosen.

## Run and test

```sh
docker compose up -d --build search-svc      # rebuild and restart after a change (nothing reloads on its own)
docker compose logs -f search-svc
docker compose exec search-svc python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8006/api/v1/health').read().decode())"

cd services/search-svc
uv sync --frozen                                   # installs exactly what uv.lock pins
uv run --frozen python -m pytest ../../tests/service_smoke -q
```

Its own tests go in `tests/` in this folder ([Test Strategy, section 4.1](../../docs/TEST_STRATEGY.md#41-unit-and-api-tests-in-the-services)); CI runs them when the folder exists. Dependencies are listed in `pyproject.toml`; after changing them, run `uv lock` here and commit both files.

## Before changing it

- The MongoDB connection, the Kafka consumer, logging, the security headers and the health endpoint come from the shared package `libs/techlearn-common` ([ADR-0028](../../docs/adr/0028-shared-python-package.md)), configured in `db/mongodb.py`, `kafka/consumer.py` and `main.py`; a change there reaches every service.
- A new path prefix needs a route in `kong/kong.yml`, with all its HTTP methods ([section 5.3](../../docs/CONTRIBUTING.md#53-routes-and-the-api)).
- A change to a route, event or collection updates its document in the same pull request ([section 9](../../docs/CONTRIBUTING.md#9-documentation-in-every-pull-request)).
- The Python rules are in [CONTRIBUTING, section 5](../../docs/CONTRIBUTING.md#5-python-standards).
