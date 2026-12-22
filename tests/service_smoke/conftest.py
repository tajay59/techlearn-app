"""
Shared smoke test for every FastAPI service. Run it from the service's own
directory so `import main` resolves to that service:

    cd services/auth-svc
    python -m pytest ../../tests/service_smoke

(`python -m pytest` puts the current directory first on sys.path.)

No MongoDB, Redis or Kafka is needed: the app's lifespan, which opens those
connections, is never started.
"""

import os

# Throwaway values so each service's config.Settings() validates.
# Overridden unconditionally so the run is hermetic, whatever the shell has set.
_SMOKE_ENV = {
    "TOKEN_SIGNING_KEY": "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",  # the all-zero test key
    "TOKEN_PUBLIC_KEYS": "O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik",
    "MFA_ENCRYPTION_KEY": "MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA=",  # valid shape, tests only
    "FERNET_KEY": "MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA=",  # valid shape, test only
    "MONGO_URI": "mongodb://127.0.0.1:1/techlearn-smoke",
    "REDIS_URL": "redis://127.0.0.1:1/0",
    "KAFKA_BOOTSTRAP_SERVERS": "127.0.0.1:1",
    # notif-svc validates this at import; its built-in default (*.local) is rejected
    # by current email-validator, so production must always set MAIL_FROM.
    "MAIL_FROM": "noreply@example.com",
    # Error reports stay off while main is imported (test_error_reporting.py turns them on).
    "SENTRY_DSN": "",
}
os.environ.update(_SMOKE_ENV)
