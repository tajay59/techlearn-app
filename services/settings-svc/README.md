# settings-svc

Platform settings (site name and description, open registration, video upload limit), the global theme, home-page banners and font pairings. Part of [TechLearn](../../README.md).

| | |
|---|---|
| **Port** | 8005, inside the Docker network only |
| **Routes** | `/api/v1/settings` (the theme is public, banners are public to read), `/api/v1/font-pairings` |
| **Owns** | [`platform_settings`](../../docs/DATA_SCHEMA.md#512-platform_settings) (one document, `_id: "platform"`), [`font_pairings`](../../docs/DATA_SCHEMA.md#513-font_pairings) |
| **Redis** | The cache instance: the theme (1 hour) and the banners (5 minutes) |
| **Kafka** | Publishes `settings.theme_updated`, `settings.banners_updated`; nothing consumes them yet |
| **Documents** | TAD · [OpenAPI](../../docs/api/settings-svc.openapi.yaml) · [Data Schema](../../docs/DATA_SCHEMA.md) · Security model |

## Worth knowing

- **Its seeding is the pattern to copy**: start-up code runs in every uvicorn worker, so it inserts with `insert_many(ordered=False)`, ignores only duplicate-key errors (11000), and gives the singleton a fixed `_id`.
- The video upload limit saved here isn't used yet: asset-svc reads its own setting (PRD MED-3; roadmap P2-20).

## Run and test

```sh
docker compose up -d --build settings-svc      # rebuild and restart after a change (nothing reloads on its own)
docker compose logs -f settings-svc
docker compose exec settings-svc python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8005/api/v1/health').read().decode())"

cd services/settings-svc
uv sync --frozen                                   # installs exactly what uv.lock pins
uv run --frozen python -m pytest ../../tests/service_smoke -q
```

Its own tests go in `tests/` in this folder ([Test Strategy, section 4.1](../../docs/TEST_STRATEGY.md#41-unit-and-api-tests-in-the-services)); CI runs them when the folder exists. Dependencies are listed in `pyproject.toml`; after changing them, run `uv lock` here and commit both files.

## Before changing it

- The token check and the MongoDB connection come from the shared package `libs/techlearn-common` ([ADR-0028](../../docs/adr/0028-shared-python-package.md)), configured in `utils/auth.py` and `db/mongodb.py`; a change there reaches every service. `kafka/producer.py` is still copied into every service that publishes: a fix to one goes into every copy, in the same pull request ([CONTRIBUTING, section 5.8](../../docs/CONTRIBUTING.md#58-code-copied-into-every-service)).
- A new path prefix needs a route in `kong/kong.yml`, with all its HTTP methods ([section 5.3](../../docs/CONTRIBUTING.md#53-routes-and-the-api)).
- A change to a route, event or collection updates its document in the same pull request ([section 9](../../docs/CONTRIBUTING.md#9-documentation-in-every-pull-request)).
- The Python rules are in [CONTRIBUTING, section 5](../../docs/CONTRIBUTING.md#5-python-standards).
