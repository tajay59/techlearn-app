"""With TL_IMPL=service these tests import the service in the current folder:
throwaway values, so that its config.Settings() validates. A test that needs
values of its own (test_auth.py) sets them before it imports the service."""

import os

if os.environ.get("TL_IMPL") == "service":
    for name, value in {
        "TOKEN_SIGNING_KEY": "A" * 43,  # the all-zero test key
        "TOKEN_PUBLIC_KEYS": "O2onvM62pC1io6jQKm8Nc2UyFXcd4kOmOsBIoYtZ2ik",
        # Valid shapes, tests only
        "MFA_ENCRYPTION_KEY": "MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA=",
        "FERNET_KEY": "MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA=",
        "MONGO_URI": "mongodb://127.0.0.1:1/techlearn-tests",
        "REDIS_URL": "redis://127.0.0.1:1/0",
        "KAFKA_BOOTSTRAP_SERVERS": "127.0.0.1:1",
        "MAIL_FROM": "noreply@example.com",
    }.items():
        os.environ.setdefault(name, value)
