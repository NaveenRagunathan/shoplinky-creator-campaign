from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-haiku-4-5-20251001"
    database_url: str = "sqlite:///./shoplinky.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    seed_size: int = 500
    shortlist_size: int = 8
    candidate_pool_size: int = 16

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()
