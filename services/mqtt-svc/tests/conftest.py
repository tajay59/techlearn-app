"""mqtt-svc's own tests. Only those in tests/api/ need MongoDB and Redis, which
come from the shared fixtures (techlearn_common.testing); none needs a broker."""

import os

# Throwaway values so config.Settings() validates when a module imports it.
os.environ.update(
    {
        "TOKEN_SIGNING_KEY": "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",  # the all-zero test key
        "TOKEN_PUBLIC_KEYS": "O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik",
        "FERNET_KEY": "MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA=",  # valid shape, tests only
        "MONGO_URI": "mongodb://127.0.0.1:1/techlearn-tests",
        "REDIS_URL": "redis://127.0.0.1:1/0",
        "KAFKA_BOOTSTRAP_SERVERS": "127.0.0.1:1",
    }
)
os.environ.pop("MQTT_ALLOW_PRIVATE_BROKERS", None)

# The API test fixtures (api, db, tokens), for tests/api/.
pytest_plugins = ["techlearn_common.testing"]
