"""Throwaway settings so config.Settings() validates; the same values as
tests/service_smoke/conftest.py. The API tests' MongoDB and Redis come from the
shared fixtures (techlearn_common.testing)."""

import os

for key, value in {
    "TOKEN_PUBLIC_KEYS": "O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik",  # of the all-zero test key
    "MONGO_URI": "mongodb://127.0.0.1:1/techlearn-smoke",
    "REDIS_URL": "redis://127.0.0.1:1/0",
    "KAFKA_BOOTSTRAP_SERVERS": "127.0.0.1:1",
}.items():
    os.environ[key] = value

# The API test fixtures (api, db, kafka_events, tokens, overtake), for tests/api/.
pytest_plugins = ["techlearn_common.testing"]
