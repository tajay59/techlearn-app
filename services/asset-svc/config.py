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
    # Comma-separated during a key change. Required. The Celery worker reads
    # this file too, so it holds no key that can sign.
    token_public_keys: str = Field(min_length=43)
    assets_path: str = "/var/techlearn/assets"
    videos_path: str = "/var/techlearn/videos"
    # nginx refuses an upload over 600 MB before it gets here (nginx/nginx.conf)
    video_max_upload_mb: int = 500
    image_max_upload_mb: int = 20
    pdf_max_upload_mb: int = 50
    service_port: int = 8004
    storage_backend: str = "local"  # "local" | "s3"
    s3_bucket: str = ""
    s3_region: str = "us-east-1"
    s3_endpoint_url: str = ""  # R2: https://<account-id>.r2.cloudflarestorage.com
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    cdn_base_url: str = (
        ""  # e.g. https://cdn.yourdomain.com — served by Cloudflare in front of R2
    )
    storage_quota_gb: float = 100.0
    # Per uploader, admins excepted; 0 turns it off (TAD RISK-27)
    storage_quota_per_user_gb: float = 20.0

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
