from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # The built-in /docs, /redoc and /openapi.json pages (API reference GR-3):
    # off unless API_DOCS_ENABLED is true, as docker-compose.yml sets it.
    api_docs_enabled: bool = False
    mongo_uri: str = "mongodb://mongodb:27017"
    mongo_db_name: str = "techlearn"
    kafka_bootstrap_servers: str = "kafka:9092"
    # This service's own user in Kafka (ADR-0032). Without a name: no sign-in.
    kafka_username: str = ""
    kafka_password: str = ""
    service_port: int = 8008

    # FastMail SMTP (same env var names as PrintIt)
    mail_username: str = ""
    mail_password: str = ""
    mail_from: str = "noreply@techlearn.local"
    mail_port: int = 587
    mail_server: str = "localhost"
    mail_from_name: str = "TechLearn"
    # The site's address, for links in e-mails (sign-in, accept an invitation)
    public_base_url: str = "http://localhost:5173"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
