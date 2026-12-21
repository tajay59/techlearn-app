from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # The built-in /docs, /redoc and /openapi.json pages (API reference GR-3):
    # off unless API_DOCS_ENABLED is true, as docker-compose.yml sets it.
    api_docs_enabled: bool = False
    mongo_uri: str = "mongodb://mongodb:27017"
    mongo_db_name: str = "techlearn"
    kafka_bootstrap_servers: str = "kafka:9092"
    service_port: int = 8006

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
