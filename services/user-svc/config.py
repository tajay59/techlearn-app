from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    mongo_uri: str = "mongodb://mongodb:27017"
    mongo_db_name: str = "techlearn"
    kafka_bootstrap_servers: str = "kafka:9092"
    secret_key: str = Field(min_length=32)  # required: an empty key would let anyone sign tokens
    service_port: int = 8002
    invite_valid_days: int = 7

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
