"""Utility functions for IPTV-Tools."""
import re
from typing import List, Optional, Set, Callable, TypeVar, Any
from src.core.models import IPTVChannel

T = TypeVar('T')


def filter_channels_by_keywords(
    channels: List[IPTVChannel],
    keywords: List[str],
    fields: Optional[List[str]] = None,
) -> List[IPTVChannel]:
    """
    Filter channels by keywords in specified fields.

    Args:
        channels: List of IPTV channels to filter
        keywords: Keywords to search for
        fields: Field names to search in (default: ["name", "group_title"])

    Returns:
        Filtered list of channels matching any keyword
    """
    if not keywords:
        return channels

    fields = fields or ["name", "group_title"]
    keywords_lower = [kw.lower() for kw in keywords]

    filtered: List[IPTVChannel] = []
    for channel in channels:
        for kw in keywords_lower:
            for field in fields:
                value: Optional[Any] = getattr(channel, field, None)
                if value and kw in str(value).lower():
                    filtered.append(channel)
                    break
            else:
                continue
            break
    return filtered


def deduplicate_channels(
    channels: List[IPTVChannel],
    key: str = "url",
) -> List[IPTVChannel]:
    """
    Remove duplicate channels based on specified key.

    Args:
        channels: List of IPTV channels
        key: Attribute name to use as unique key (default: "url")

    Returns:
        List of unique channels
    """
    seen: Set[str] = set()
    unique: List[IPTVChannel] = []

    for channel in channels:
        identifier: Optional[Any] = getattr(channel, key, None)
        if identifier and str(identifier) not in seen:
            seen.add(str(identifier))
            unique.append(channel)

    return unique


def normalize_url(url: str) -> str:
    """
    Normalize URL by removing trailing slashes and whitespace.

    Args:
        url: URL to normalize

    Returns:
        Normalized URL
    """
    return url.strip().rstrip("/")


def is_valid_url(url: str) -> bool:
    """
    Basic URL validation.

    Args:
        url: URL to validate

    Returns:
        True if URL appears valid
    """
    pattern = re.compile(
        r'^https?://'
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'
        r'localhost|'
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'
        r'(?::\d+)?'
        r'(?:/?|[/?]\S+)$',
        re.IGNORECASE,
    )
    return bool(pattern.match(url)) if url else False


def truncate_string(s: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    Truncate string to maximum length with suffix.

    Args:
        s: String to truncate
        max_length: Maximum length (including suffix)
        suffix: Suffix to append when truncated

    Returns:
        Truncated string
    """
    if len(s) <= max_length:
        return s
    return s[: max_length - len(suffix)] + suffix
