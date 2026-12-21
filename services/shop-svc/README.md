# shop-svc

The hardware catalogue: products with categories, tags, stock, bundles and the tutorials that use them; a stock overview. Part of [TechLearn](../../README.md).

| | |
|---|---|
| **Port** | 8010, inside the Docker network only |
| **Routes** | `/api/v1/shop/products`, `/api/v1/shop/products/{id}`, `/api/v1/shop/categories`, `/api/v1/shop/warehouse` |
| **Owns** | [`shop_products`](../../docs/DATA_SCHEMA.md#515-shop_products) |
| **Redis** | The cache instance: product lists and categories (60 s), the stock overview (30 s) |
| **Kafka** | Publishes `shop.product_created`, `shop.product_updated`, `shop.product_deleted`; nothing consumes them yet |
| **Documents** | TAD · [OpenAPI](../../docs/api/shop-svc.openapi.yaml) · [Data Schema](../../docs/DATA_SCHEMA.md) · Security model |

## Worth knowing

- At start-up it creates its indexes and seeds sample products, safely when workers race.
- Two changes are decided: prices become whole cents in `price_minor`, in one store currency (Data Schema D-11), and the tutorials that use a part come from a parts-list block instead of `tutorial_paths` (D-9).

## Run and test

```sh
docker compose up -d --build shop-svc      # rebuild and restart after a change (nothing reloads on its own)
docker compose logs -f shop-svc
docker compose exec shop-svc python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8010/api/v1/health').read().decode())"

cd services/shop-svc
uv sync --frozen                                   # installs exactly what uv.lock pins
uv run --frozen python -m pytest ../../tests/service_smoke -q
```

Its own tests go in `tests/` in this folder ([Test Strategy, section 4.1](../../docs/TEST_STRATEGY.md#41-unit-and-api-tests-in-the-services)); CI runs them when the folder exists. Dependencies are listed in `pyproject.toml`; after changing them, run `uv lock` here and commit both files.

## Before changing it

- The token check and the MongoDB connection come from the shared package `libs/techlearn-common` ([ADR-0028](../../docs/adr/0028-shared-python-package.md)), configured in `utils/auth.py` and `db/mongodb.py`; a change there reaches every service. `kafka/producer.py` is still copied into every service that publishes: a fix to one goes into every copy, in the same pull request ([CONTRIBUTING, section 5.8](../../docs/CONTRIBUTING.md#58-code-copied-into-every-service)).
- A new path prefix needs a route in `kong/kong.yml`, with all its HTTP methods ([section 5.3](../../docs/CONTRIBUTING.md#53-routes-and-the-api)).
- A change to a route, event or collection updates its document in the same pull request ([section 9](../../docs/CONTRIBUTING.md#9-documentation-in-every-pull-request)).
- The Python rules are in [CONTRIBUTING, section 5](../../docs/CONTRIBUTING.md#5-python-standards).
