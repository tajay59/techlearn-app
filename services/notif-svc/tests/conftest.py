"""Throwaway settings so the handlers can be imported without MongoDB, Kafka
or a mail server; the same values as tests/service_smoke/conftest.py. The API
tests' MongoDB comes from the shared fixtures (techlearn_common.testing)."""

import os

for key, value in {
    "MONGO_URI": "mongodb://127.0.0.1:1/techlearn-smoke",
    "KAFKA_BOOTSTRAP_SERVERS": "127.0.0.1:1",
    "MAIL_FROM": "noreply@example.com",
}.items():
    os.environ[key] = value

# The API test fixtures (api, db, kafka_events), for tests/api/.
pytest_plugins = ["techlearn_common.testing"]
