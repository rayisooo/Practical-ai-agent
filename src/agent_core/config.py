# Environment validation and LLM setup.
# Safely loads environment variables with sensible defaults and validates keys.

from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    open_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    stock_api_key: Optional[str] = None
    env: str = "development"

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()