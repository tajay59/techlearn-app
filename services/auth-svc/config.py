from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # The built-in /docs, /redoc and /openapi.json pages (API reference GR-3):
    # off unless API_DOCS_ENABLED is true, as docker-compose.yml sets it.
    api_docs_enabled: bool = False
    mongo_uri: str = "mongodb://mongodb:27017"
    mongo_db_name: str = "techlearn"
    redis_url: str = "redis://redis:6379"
    kafka_bootstrap_servers: str = "kafka:9092"
    # This service's own user in Kafka (ADR-0033). Without a name: no sign-in.
    kafka_username: str = ""
    kafka_password: str = ""
    # The Ed25519 private key that signs access tokens: only this service holds
    # it (ADR-0029). base64url of the 32 raw bytes (scripts/ops/gen-token-keys.sh).
    # Required.
    token_signing_key: str = Field(min_length=43)
    # Extra public keys that tokens may still be checked against during a key
    # change; this service's own public key is always accepted.
    token_public_keys: str = ""
    # Encrypts the secrets of people's authenticator apps (ADR-0031): a Fernet
    # key that only this service holds, apart from FERNET_KEY
    # (scripts/ops/gen-mfa-key.sh). Required. During a key change, several
    # separated by commas: the first encrypts.
    mfa_encryption_key: str = Field(min_length=44)
    # How long someone has for the code after the password, and to set up an app.
    second_factor_code_seconds: int = 300
    second_factor_setup_seconds: int = 900
    # Not taken from .env by docker-compose.yml: 15 minutes is how long an ended
    # session's access token can still work (ADR-0030).
    access_token_expire_minutes: int = 15
    # A session ends when it isn't used for this many days, and in any case
    # session_max_days after the sign-in.
    refresh_token_expire_days: int = 7
    session_max_days: int = 30
    service_port: int = 8001

    otp_expire_seconds: int = 900

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
