"""Application configuration management."""
from functools import lru_cache
from typing import List, Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Database
    database_url: str = "sqlite+aiosqlite:///iptv.db"

    # Scraper
    github_token: Optional[str] = None
    scraper_timeout: float = 30.0
    max_web_search_results: int = 10

    # Validator
    validation_timeout: float = 10.0
    validation_max_concurrent: int = 50

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: List[str] = ["http://localhost:5173", "http://localhost:3000"]
    api_key: str = "dev-api-key-change-in-production"

    # Logging
    log_level: str = "INFO"
    log_file: str = "iptv.log"

    # Scheduler
    enable_scheduler: bool = False
    revalidate_interval_hours: int = 6

    # Cache
    cache_ttl_seconds: int = 86400  # 24 hours
    max_cache_size: int = 1000

    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        import os
        return os.getenv("ENVIRONMENT", "development") == "production"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
