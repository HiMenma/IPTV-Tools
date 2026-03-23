"""Logging configuration for IPTV-Tools."""
import logging
import re
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler
from typing import Optional


class SensitiveDataFilter(logging.Filter):
    """Filter to mask sensitive data in log records."""

    SENSITIVE_PATTERNS = [
        (r'token=[\w\-_.]+', 'token=***'),
        (r'Authorization:\s*Bearer\s*[\w\-_.]+', 'Authorization: Bearer ***'),
        (r'Authorization:\s*token\s*[\w\-_.]+', 'Authorization: token ***'),
        (r'api_key=[\w\-_.]+', 'api_key=***'),
        (r'GITHUB_TOKEN=[\w\-_.]+', 'GITHUB_TOKEN=***'),
        (r'password=[\w\-_.@]+', 'password=***'),
        (r'secret=[\w\-_.]+', 'secret=***'),
    ]

    def filter(self, record: logging.LogRecord) -> bool:
        """Mask sensitive data in log record."""
        if isinstance(record.msg, str):
            for pattern, replacement in self.SENSITIVE_PATTERNS:
                record.msg = re.sub(pattern, replacement, record.msg, flags=re.IGNORECASE)
        if record.args:
            record.args = tuple(
                re.sub(pattern, replacement, str(arg), flags=re.IGNORECASE)
                if isinstance(arg, str) else arg
                for arg in record.args
                for pattern, replacement in [self.SENSITIVE_PATTERNS[0]]  # Just to iterate
            )
            # Simpler approach for args
            args_list = list(record.args)
            for i, arg in enumerate(args_list):
                if isinstance(arg, str):
                    for pattern, replacement in self.SENSITIVE_PATTERNS:
                        args_list[i] = re.sub(pattern, replacement, arg, flags=re.IGNORECASE)
            record.args = tuple(args_list)
        return True


def setup_logging(
    log_file: Optional[str] = None,
    level: str = "INFO",
    log_to_file: bool = True,
    log_to_console: bool = True,
) -> None:
    """
    Configure logging for the application.

    Args:
        log_file: Path to log file (default: iptv.log)
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_to_file: Whether to log to file
        log_to_console: Whether to log to console
    """
    log_format = (
        "%(asctime)s | %(levelname)-8s | %(name)s | %(filename)s:%(lineno)d | %(message)s"
    )
    date_format = "%Y-%m-%d %H:%M:%S"

    # Get root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level.upper()))

    # Remove existing handlers
    root_logger.handlers.clear()

    # Create formatter
    formatter = logging.Formatter(log_format, datefmt=date_format)

    # Console handler
    if log_to_console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        console_handler.addFilter(SensitiveDataFilter())
        root_logger.addHandler(console_handler)

    # File handler with rotation
    if log_to_file and log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            log_path,
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5,
            encoding="utf-8",
        )
        file_handler.setFormatter(formatter)
        file_handler.addFilter(SensitiveDataFilter())
        root_logger.addHandler(file_handler)

    # Suppress noisy third-party loggers
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy").setLevel(logging.WARNING)
    logging.getLogger("aiosqlite").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance with the specified name.

    Args:
        name: Logger name (usually __name__)

    Returns:
        Configured logger instance
    """
    return logging.getLogger(name)
