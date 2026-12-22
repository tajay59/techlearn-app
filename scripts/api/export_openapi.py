"""Print one service's generated OpenAPI schema as JSON (step 1 of 2).

Run it inside the service's own environment, from the service's folder, so
that `import main` is that service (as with tests/service_smoke):

    cd services/auth-svc
    uv run --frozen python ../../scripts/api/export_openapi.py > /tmp/auth-svc.json

or inside the service's image, which needs nothing installed on the host:

    docker run -i --rm -w /app <image> python - < scripts/api/export_openapi.py

Step 2, scripts/api/build_openapi.py, merges this with the reviewed supplement
in docs/api/supplements/ and writes docs/api/<service>.openapi.yaml.

Only the standard library is used here, so it runs in any service's
environment. No MongoDB, Redis or Kafka is needed: the app's lifespan, which
opens those connections, never starts.
"""

import inspect
import json
import os
import sys

# Throwaway settings so config.Settings() validates; the same values as
# tests/service_smoke/conftest.py. Nothing connects anywhere.
os.environ.update(
    {
        "TOKEN_SIGNING_KEY": "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",  # the all-zero test key
        "TOKEN_PUBLIC_KEYS": "O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik",
        "MFA_ENCRYPTION_KEY": "MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA=",  # valid shape, tests only
        "FERNET_KEY": "MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA=",
        "MONGO_URI": "mongodb://127.0.0.1:1/techlearn-export",
        "REDIS_URL": "redis://127.0.0.1:1/0",
        "KAFKA_BOOTSTRAP_SERVERS": "127.0.0.1:1",
        "MAIL_FROM": "noreply@example.com",
    }
)
sys.path.insert(0, os.getcwd())

from fastapi.routing import APIRoute  # noqa: E402

import main  # noqa: E402  (the service in the current folder)

app = main.app
spec = app.openapi()
root = os.path.dirname(os.path.abspath(inspect.getfile(main)))


def _routes():
    """(path, methods, endpoint) for every route in the schema. FastAPI 0.168
    keeps included routers as _IncludedRouter entries in app.routes, and
    iter_route_contexts() flattens them; older versions list APIRoutes directly."""
    try:
        from fastapi.routing import iter_route_contexts
    except ImportError:
        for r in app.routes:
            if isinstance(r, APIRoute) and r.include_in_schema:
                yield r.path_format, r.methods, r.endpoint
        return
    for c in iter_route_contexts(app.routes):
        if isinstance(c.route, APIRoute) and c.route.include_in_schema:
            yield c.path_format, c.methods, c.endpoint


# Name the code behind each operation, so a reader can find it. Module and
# function only, no line numbers, so ordinary edits don't change the output.
for path, methods, fn in _routes():
    try:
        rel = os.path.relpath(inspect.getfile(fn), root).replace(os.sep, "/")
    except (TypeError, ValueError):
        continue
    # A handler from the shared package (the health check): main.py adds it, and
    # the package's own path differs between a checkout and an image.
    if rel.startswith(("../", "/")) or "site-packages/" in rel:
        rel = "main.py"
    for method in methods or ():
        op = spec.get("paths", {}).get(path, {}).get(method.lower())
        if op is not None:
            op["x-source"] = f"{rel}:{fn.__name__}"

json.dump(spec, sys.stdout, indent=1)
sys.stdout.write("\n")
