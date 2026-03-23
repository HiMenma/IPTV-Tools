"""IPTV-org API scraper."""
from typing import List

import httpx

from src.config import get_settings
from src.core.models import IPTVChannel, IPTVPlaylist
from src.logging_config import get_logger
from src.scraper.base import BaseScraper

logger = get_logger(__name__)


class IPTVOrgScraper(BaseScraper):
    """Scraper for iptv-org API streams."""

    STREAMS_URL = "https://iptv-org.github.io/api/streams.json"

    def __init__(self) -> None:
        """Initialize IPTV-org scraper."""
        logger.debug("IPTVOrgScraper initialized")

    async def search(self, keyword: str) -> IPTVPlaylist:
        """
        Search for IPTV channels by keyword.

        Args:
            keyword: Search keyword

        Returns:
            IPTVPlaylist with matching channels
        """
        all_channels: List[IPTVChannel] = []
        kw_lower = keyword.lower()

        logger.info(f"IPTV-org scraper searching for: {keyword}")

        async with httpx.AsyncClient(
            timeout=get_settings().scraper_timeout
        ) as client:
            try:
                response = await client.get(self.STREAMS_URL)
                if response.status_code == 200:
                    streams = response.json()

                    for stream in streams:
                        channel_id = stream.get("channel", "Unknown")
                        url = stream.get("url", "")

                        if kw_lower in channel_id.lower() or kw_lower in url.lower():
                            all_channels.append(
                                IPTVChannel(
                                    name=channel_id,
                                    url=url,
                                    group_title="IPTV-org",
                                    extra_metadata={"source": "iptv-org"},
                                )
                            )

                    logger.info(f"IPTV-org scraper found {len(all_channels)} channels")

            except httpx.TimeoutException:
                logger.warning("Timeout fetching iptv-org streams")
            except Exception as e:
                logger.error(f"Error fetching iptv-org streams: {e}")

        return IPTVPlaylist(channels=all_channels)
