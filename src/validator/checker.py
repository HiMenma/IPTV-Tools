"""Stream validator module."""
import asyncio
import time
from typing import Callable, List, Optional, Tuple

import httpx

from src.config import get_settings
from src.core.models import IPTVChannel, IPTVPlaylist
from src.logging_config import get_logger

logger = get_logger(__name__)


class StreamValidator:
    """Validates IPTV stream availability and latency."""

    def __init__(
        self,
        timeout: Optional[float] = None,
        max_concurrent: Optional[int] = None,
    ) -> None:
        """
        Initialize stream validator.

        Args:
            timeout: Request timeout in seconds (default: from settings)
            max_concurrent: Maximum concurrent validations (default: from settings)
        """
        settings = get_settings()
        self.timeout = timeout or settings.validation_timeout
        self.semaphore = asyncio.Semaphore(max_concurrent or settings.validation_max_concurrent)
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        logger.debug(f"StreamValidator initialized: timeout={self.timeout}s, max_concurrent={max_concurrent}")

    async def validate_stream(
        self,
        channel: IPTVChannel,
    ) -> Tuple[IPTVChannel, bool, float, Optional[str]]:
        """
        Validate a single stream.

        Args:
            channel: IPTVChannel to validate

        Returns:
            Tuple of (channel, is_valid, latency_ms, error_message)
        """
        async with self.semaphore:
            start_time = time.perf_counter()
            try:
                async with httpx.AsyncClient(
                    headers=self.headers,
                    timeout=self.timeout,
                    follow_redirects=True,
                ) as client:
                    # Try HEAD first (faster)
                    response = await client.head(channel.url)

                    # Some servers don't support HEAD, try GET with range
                    if response.status_code >= 400:
                        response = await client.get(
                            channel.url,
                            headers={"Range": "bytes=0-1024"},
                        )

                    latency = (time.perf_counter() - start_time) * 1000

                    if response.status_code < 400:
                        content_type = response.headers.get("Content-Type", "unknown")
                        channel.extra_metadata["content_type"] = content_type
                        channel.extra_metadata["latency_ms"] = f"{latency:.2f}"
                        logger.debug(f"Valid: {channel.name} ({latency:.0f}ms)")
                        return channel, True, latency, None
                    else:
                        logger.debug(f"Invalid: {channel.name} (HTTP {response.status_code})")
                        return channel, False, latency, f"HTTP {response.status_code}"

            except asyncio.TimeoutError as e:
                latency = (time.perf_counter() - start_time) * 1000
                logger.debug(f"Timeout: {channel.name} ({latency:.0f}ms)")
                return channel, False, latency, "Timeout"
            except Exception as e:
                latency = (time.perf_counter() - start_time) * 1000
                logger.debug(f"Error: {channel.name} - {e}")
                return channel, False, latency, str(e)

    async def validate_playlist(
        self,
        playlist: IPTVPlaylist,
        on_progress: Optional[Callable[[IPTVChannel, bool, float, Optional[str]], None]] = None,
        batch_size: int = 100,
    ) -> IPTVPlaylist:
        """
        Validate all channels in a playlist.

        Args:
            playlist: IPTVPlaylist to validate
            on_progress: Optional callback for progress updates
            batch_size: Number of channels to validate in each batch

        Returns:
            IPTVPlaylist with only valid channels
        """
        valid_channels: List[IPTVChannel] = []
        total = len(playlist.channels)
        logger.info(f"Validating {total} streams in batches of {batch_size}")

        for i in range(0, total, batch_size):
            batch = playlist.channels[i : i + batch_size]
            tasks = [self.validate_stream(channel) for channel in batch]
            results = await asyncio.gather(*tasks)

            for channel, is_valid, latency, error in results:
                if is_valid:
                    valid_channels.append(channel)
                if on_progress:
                    on_progress(channel, is_valid, latency, error)

            # Yield control to event loop
            await asyncio.sleep(0)

        logger.info(f"Validation complete: {len(valid_channels)}/{total} valid")
        return IPTVPlaylist(channels=valid_channels)
