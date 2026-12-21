"""Throwaway settings so the routers can be imported without MongoDB or Kafka;
the same values as tests/service_smoke/conftest.py."""
import os

for key, value in {
    "TOKEN_PUBLIC_KEYS": "O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik",  # of the all-zero test key
    "MONGO_URI": "mongodb://127.0.0.1:1/techlearn-smoke",
    "KAFKA_BOOTSTRAP_SERVERS": "127.0.0.1:1",
}.items():
    os.environ[key] = value
