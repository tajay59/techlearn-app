from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    mongo_uri: str = "mongodb://mongodb:27017"
    mongo_db_name: str = "techlearn"
    kafka_bootstrap_servers: str = "kafka:9092"
    service_port: int = 8006

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
