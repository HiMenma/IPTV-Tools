"""Custom exceptions for IPTV-Tools."""
from typing import Optional, Any


class IPTVToolsError(Exception):
    """Base exception for all IPTV-Tools errors."""

    def __init__(self, message: str, details: Optional[Any] = None):
        self.message = message
        self.details = details
        super().__init__(self.message)


class ScraperError(IPTVToolsError):
    """Base exception for scraper errors."""


class NetworkError(ScraperError):
    """Network-related errors (timeout, connection failed, etc.)."""


class ParseError(ScraperError):
    """Parsing errors (invalid M3U format, malformed data, etc.)."""


class SourceUnavailableError(ScraperError):
    """Source is temporarily unavailable (404, 503, rate limited, etc.)."""


class DatabaseError(IPTVToolsError):
    """Database-related errors."""


class ValidationError(IPTVToolsError):
    """Stream validation errors."""


class ConfigurationError(IPTVToolsError):
    """Configuration-related errors."""


class AuthenticationError(IPTVToolsError):
    """Authentication/authorization errors."""
