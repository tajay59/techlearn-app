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
    # The public key(s) that check access tokens; they can't sign (ADR-0029).
    # Comma-separated during a key change. Required.
    token_public_keys: str = Field(min_length=43)
    service_port: int = 8010

    # Warehouse display config (override via env)
    same_day_cutoff: str = "16:00 CET"
    lab_status: str = "open"
    lab_engineers: int = 4

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
