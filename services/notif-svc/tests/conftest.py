"""Throwaway settings so the handlers can be imported without MongoDB, Kafka
or a mail server; the same values as tests/service_smoke/conftest.py."""

import os

for key, value in {
    "MONGO_URI": "mongodb://127.0.0.1:1/techlearn-smoke",
    "KAFKA_BOOTSTRAP_SERVERS": "127.0.0.1:1",
    "MAIL_FROM": "noreply@example.com",
}.items():
    os.environ[key] = value
