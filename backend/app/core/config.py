from __future__ import annotations

import os
from functools import lru_cache
from pydantic import BaseSettings


class Settings(BaseSettings):
    environment: str = os.getenv("ENVIRONMENT", "development")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./buildr.db")
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379")
    anthropic_api_key: str | None = os.getenv("ANTHROPIC_API_KEY")
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")


@lru_cache()
def get_settings() -> Settings:
    return Settings()
