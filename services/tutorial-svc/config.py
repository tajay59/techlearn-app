from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # The built-in /docs, /redoc and /openapi.json pages (API reference GR-3):
    # off unless API_DOCS_ENABLED is true, as docker-compose.yml sets it.
    api_docs_enabled: bool = False
    mongo_uri: str = "mongodb://mongodb:27017"
    mongo_db_name: str = "techlearn"
    # Durable Redis (noeviction): editing locks, WebSocket tickets.
    redis_url: str = "redis://redis:6379"
    # Cache Redis (allkeys-lru): list caches and pub/sub. Empty = use redis_url.
    redis_cache_url: str = ""
    kafka_bootstrap_servers: str = "kafka:9092"
    # This service's own user in Kafka (ADR-0032). Without a name: no sign-in.
    kafka_username: str = ""
    kafka_password: str = ""
    service_port: int = 8003
    # The public key(s) that check access tokens; they can't sign (ADR-0029).
    # Comma-separated during a key change. Required.
    token_public_keys: str = Field(min_length=43)
    ws_allowed_origins: str = "http://localhost:5173,http://localhost:4173"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
