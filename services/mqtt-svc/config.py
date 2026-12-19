from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    mongo_uri: str = "mongodb://mongodb:27017"
    mongo_db_name: str = "techlearn"
    redis_url: str = "redis://redis:6379"
    kafka_bootstrap_servers: str = "kafka:9092"
    secret_key: str = Field(min_length=32)  # required: an empty key would let anyone sign tokens
    fernet_key: str = ""
    mqtt_internal_url: str = "mqtt://mosquitto:1883"
    service_port: int = 8007

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
