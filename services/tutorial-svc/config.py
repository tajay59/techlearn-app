from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    mongo_uri: str = "mongodb://mongodb:27017"
    mongo_db_name: str = "techlearn"
    # Durable Redis (noeviction): editing locks, WebSocket tickets.
    redis_url: str = "redis://redis:6379"
    # Cache Redis (allkeys-lru): list caches and pub/sub. Empty = use redis_url.
    redis_cache_url: str = ""
    kafka_bootstrap_servers: str = "kafka:9092"
    service_port: int = 8003
    secret_key: str = Field(min_length=32)  # required: an empty key would let anyone sign tokens
    ws_allowed_origins: str = "http://localhost:5173,http://localhost:4173"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
