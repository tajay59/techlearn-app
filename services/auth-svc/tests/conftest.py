"""Throwaway settings so the routers can be imported without MongoDB, Redis or
Kafka; the same values as tests/service_smoke/conftest.py, which also
overwrites them, so the run doesn't depend on the shell's environment."""

import os

for key, value in {
    "TOKEN_SIGNING_KEY": "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",  # the all-zero test key
    "TOKEN_PUBLIC_KEYS": "O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik",
    "MFA_ENCRYPTION_KEY": "MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA=",  # valid shape, tests only
    "MONGO_URI": "mongodb://127.0.0.1:1/techlearn-smoke",
    "REDIS_URL": "redis://127.0.0.1:1/0",
    "KAFKA_BOOTSTRAP_SERVERS": "127.0.0.1:1",
}.items():
    os.environ[key] = value
os.environ.pop("PASSWORD_HASH", None)

# The API test fixtures (api, db, kafka_events, tokens), for tests/api/.
pytest_plugins = ["techlearn_common.testing"]
