# asset-svc

Uploads (images, video, PDF), checked by their content; images resized to WebP and PDF thumbnails; video transcoded with FFmpeg in Celery; de-duplication by content hash; quotas; tags, trash, restore and permanent deletion; where each file is used; serving files at `/media/{id}`. Part of [TechLearn](../../README.md).

| | |
|---|---|
| **Port** | 8004, inside the Docker network only |
| **Routes** | `/api/v1/assets/*`; `/media/{id}`, public |
| **Owns** | [`assets`](../../docs/DATA_SCHEMA.md#59-assets), [`asset_refs`](../../docs/DATA_SCHEMA.md#510-asset_refs-to-be-retired), [`storage_files`](../../docs/DATA_SCHEMA.md#511-storage_files-to-be-retired) |
| **Redis** | The durable instance: the Celery queue and results, the quota counter, single-use progress-stream tokens, the upload rate limit; publishes upload and transcoding progress |
| **Kafka** | Publishes `asset.ready` and `asset.failed` (worker; the API sends the ones that had to wait) |
| **Documents** | TAD · [OpenAPI](../../docs/api/asset-svc.openapi.yaml) · [Data Schema](../../docs/DATA_SCHEMA.md) · Security model |

## Worth knowing

- **One image, three containers:** the API (`asset-svc`), the Celery worker (`asset-celery-worker`, 4 processes) and Celery beat (`asset-celery-beat`: empties the trash every night and recovers stuck uploads every 15 minutes). After a change, rebuild all three: `docker compose up -d --build asset-svc asset-celery-worker asset-celery-beat`.
- The image installs FFmpeg and `libmagic1`. To run its tests on your machine, you need `libmagic` too.
- `STORAGE_BACKEND` chooses local volumes or S3-compatible storage (Cloudflare R2).
- The worker and beat log in the same JSON format as the API: `celery_app.py` keeps Celery from setting up its own logging, and `--quiet` leaves out its start-up banner.
- Uploads, storage and transcoding are on the security-critical list: run `/security-review` when they change.

## Run and test

```sh
docker compose up -d --build asset-svc      # rebuild and restart after a change (nothing reloads on its own)
docker compose logs -f asset-svc
docker compose exec asset-svc python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8004/api/v1/health').read().decode())"

cd services/asset-svc
uv sync --frozen                                   # installs exactly what uv.lock pins
uv run --frozen python -m pytest tests ../../tests/service_smoke -q
```

The tests in `tests/api/` need MongoDB and Redis, and skip without them: start `tests/compose.test.yml` first ([Test Strategy, section 4.1](../../docs/TEST_STRATEGY.md#41-unit-and-api-tests-in-the-services)). `tests/conftest.py` gives every test storage folders of its own and records the video jobs instead of queuing them, so no FFmpeg, Celery worker or bucket is needed. CI holds the critical files at 90% coverage or more. Dependencies are listed in `pyproject.toml`; after changing them, run `uv lock` here and commit both files.

## Before changing it

- The token check, the MongoDB connection, the Kafka producer, logging, the security headers and the health endpoint come from the shared package `libs/techlearn-common` ([ADR-0028](../../docs/adr/0028-shared-python-package.md)), configured in `utils/auth.py`, `db/mongodb.py` and `kafka/producer.py` (with this service's topics); a change there reaches every service.
- A new path prefix needs a route in `kong/kong.yml`, with all its HTTP methods ([section 5.3](../../docs/CONTRIBUTING.md#53-routes-and-the-api)).
- A change to a route, event or collection updates its document in the same pull request ([section 9](../../docs/CONTRIBUTING.md#9-documentation-in-every-pull-request)).
- The Python rules are in [CONTRIBUTING, section 5](../../docs/CONTRIBUTING.md#5-python-standards).
