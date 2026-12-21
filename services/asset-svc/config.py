from pydantic_settings import BaseSettings
from pydantic import field_validator


class Settings(BaseSettings):
    # The built-in /docs, /redoc and /openapi.json pages (API reference GR-3):
    # off unless API_DOCS_ENABLED is true, as docker-compose.yml sets it.
    api_docs_enabled: bool = False
    mongo_uri: str = "mongodb://mongodb:27017"
    mongo_db_name: str = "techlearn"
    redis_url: str = "redis://redis:6379"
    kafka_bootstrap_servers: str = "kafka:9092"
    secret_key: str = ""
    assets_path: str = "/var/techlearn/assets"
    videos_path: str = "/var/techlearn/videos"
    video_max_upload_mb: int = 500
    service_port: int = 8004
    storage_backend: str = "local"  # "local" | "s3"
    s3_bucket: str = ""
    s3_region: str = "us-east-1"
    s3_endpoint_url: str = ""       # R2: https://<account-id>.r2.cloudflarestorage.com
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    cdn_base_url: str = ""          # e.g. https://cdn.yourdomain.com — served by Cloudflare in front of R2
    storage_quota_gb: float = 100.0
    # Per uploader, admins excepted; 0 turns it off (TAD RISK-27)
    storage_quota_per_user_gb: float = 20.0
    sentry_dsn: str = ""

    @field_validator("secret_key")
    @classmethod
    def secret_key_must_be_strong(cls, v: str) -> str:
        if not v or len(v) < 32:
            raise ValueError("SECRET_KEY must be set and at least 32 characters long")
        return v

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
