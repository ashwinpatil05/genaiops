"""Application configuration via environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:dev@localhost:5432/genaiops"
    hitl_api_key: str = "dev-key"

    model_config = {"env_prefix": "HITL_"}


settings = Settings()
