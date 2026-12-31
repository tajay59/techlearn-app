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
    # The public key(s) that check access tokens; they can't sign (ADR-0029).
    # Comma-separated during a key change. Required.
    token_public_keys: str = Field(min_length=43)
    site_name: str = "TechLearn"
    site_description: str = "Interactive Engineering Tutorials"
    video_max_upload_mb: int = 500
    open_registration: bool = True
    service_port: int = 8005

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
