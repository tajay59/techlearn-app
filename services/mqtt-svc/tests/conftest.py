"""mqtt-svc's own tests. No MongoDB, Redis, Kafka or broker is needed."""
import os

# Throwaway values so config.Settings() validates when a module imports it.
os.environ.update({
    "SECRET_KEY": "mqtt-svc-tests-secret-not-for-production",
    "FERNET_KEY": "MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA=",  # valid shape, tests only
    "MONGO_URI": "mongodb://127.0.0.1:1/techlearn-tests",
    "REDIS_URL": "redis://127.0.0.1:1/0",
    "KAFKA_BOOTSTRAP_SERVERS": "127.0.0.1:1",
})
os.environ.pop("MQTT_ALLOW_PRIVATE_BROKERS", None)
