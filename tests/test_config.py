"""Tests for configuration and settings."""
import os
import pytest

from src.config import Settings, get_settings


class TestSettings:
    """Test cases for Settings class."""

    def test_default_settings(self) -> None:
        """Test default settings values."""
        settings = Settings()

        assert settings.database_url == "sqlite+aiosqlite:///iptv.db"
        assert settings.scraper_timeout == 30.0
        assert settings.validation_timeout == 10.0
        assert settings.validation_max_concurrent == 50
        assert settings.api_host == "0.0.0.0"
        assert settings.api_port == 8000
        assert settings.log_level == "INFO"
        assert settings.log_file == "iptv.log"

    def test_settings_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test settings loaded from environment variables."""
        monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///test.db")
        monkeypatch.setenv("API_PORT", "9000")
        monkeypatch.setenv("LOG_LEVEL", "DEBUG")

        settings = Settings()

        assert settings.database_url == "sqlite+aiosqlite:///test.db"
        assert settings.api_port == 9000
        assert settings.log_level == "DEBUG"

    def test_settings_cors_origins(self) -> None:
        """Test CORS origins setting."""
        settings = Settings()
        assert "http://localhost:5173" in settings.cors_origins

    def test_settings_is_production(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test is_production property."""
        settings = Settings()
        assert settings.is_production is False

        monkeypatch.setenv("ENVIRONMENT", "production")
        # Need to create new instance since Settings may be cached
        prod_settings = Settings()
        assert prod_settings.is_production is True

    def test_get_settings_cached(self) -> None:
        """Test that get_settings returns cached instance."""
        settings1 = get_settings()
        settings2 = get_settings()

        assert settings1 is settings2

    def test_github_token_optional(self) -> None:
        """Test that GitHub token is optional."""
        settings = Settings()
        assert settings.github_token is None

    def test_cache_settings(self) -> None:
        """Test cache-related settings."""
        settings = Settings()

        assert settings.cache_ttl_seconds == 86400  # 24 hours
        assert settings.max_cache_size == 1000
