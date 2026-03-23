"""GitHub IPTV source scraper."""
from typing import List, Optional

import httpx

from src.config import get_settings
from src.core.models import IPTVChannel, IPTVPlaylist
from src.core.parser import M3UParser
from src.logging_config import get_logger
from src.scraper.base import BaseScraper
from src.utils import deduplicate_channels

logger = get_logger(__name__)


class GitHubScraper(BaseScraper):
    """Scraper for GitHub-based IPTV sources."""

    POPULAR_SOURCES: List[str] = [
        # Main aggregators
        "https://iptv-org.github.io/iptv/index.m3u",
        "https://iptv-org.github.io/iptv/categories/sports.m3u",
        "https://iptv-org.github.io/iptv/categories/auto.m3u",
        "https://iptv-org.github.io/iptv/languages/zho.m3u",
        "https://iptv-org.github.io/iptv/languages/eng.m3u",
        # Community curated lists
        "https://raw.githubusercontent.com/Guover/IPTV/main/IPTV.m3u",
        "https://raw.githubusercontent.com/joevess/IPTV/main/iptv.m3u",
        "https://raw.githubusercontent.com/YueChan/Live/main/IPTV.m3u",
        "https://raw.githubusercontent.com/fanmingming/live/main/tv/m3u/ipv6.m3u",
        "https://raw.githubusercontent.com/BurningC4/IPTV/main/iptv.m3u",
        "https://raw.githubusercontent.com/YanG-1989/m3u/main/Gather.m3u",
        "https://raw.githubusercontent.com/vbskycn/iptv/master/tv.m3u",
        "https://raw.githubusercontent.com/billy21/TVlist-oc/master/view.m3u",
        "https://raw.githubusercontent.com/Moexin/IPTV/master/IPTV.m3u",
        "https://raw.githubusercontent.com/kilinkis/iptv/master/iptv.m3u",
        "https://raw.githubusercontent.com/blackbird-iptv/tv/main/iptv.m3u",
        "https://raw.githubusercontent.com/best-iptv/best-iptv/master/iptv.m3u",
        "https://raw.githubusercontent.com/Free-IPTV/Free-IPTV/master/playlist.m3u",
        "https://raw.githubusercontent.com/iptv-org/iptv/master/streams/cn.m3u",
        "https://raw.githubusercontent.com/iptv-org/iptv/master/streams/tw.m3u",
        "https://raw.githubusercontent.com/iptv-org/iptv/master/streams/hk.m3u",
        "https://raw.githubusercontent.com/Tiptipti/Live/master/live.m3u",
    ]

    RELATED_KEYWORDS = {
        "f1": ["formula", "sky sports f1", "bein sports", "espn", "star sports"],
        "formula 1": ["formula", "sky sports f1", "bein sports", "espn"],
        "formula1": ["formula", "sky sports f1", "bein sports", "espn"],
    }

    def __init__(self, token: Optional[str] = None) -> None:
        """
        Initialize GitHub scraper.

        Args:
            token: Optional GitHub personal access token for higher rate limits
        """
        settings = get_settings()
        self.token = token or settings.github_token
        self.headers = {"User-Agent": "IPTV-Tools-Scraper/0.2.0"}
        if self.token:
            self.headers["Authorization"] = f"token {self.token}"
        logger.debug("GitHubScraper initialized")

    async def search(self, keyword: str) -> IPTVPlaylist:
        """
        Search for IPTV channels by keyword.

        Args:
            keyword: Search keyword

        Returns:
            IPTVPlaylist with matching channels
        """
        all_channels: List[IPTVChannel] = []

        # Expand keywords for related searches
        search_keywords = [keyword.lower()]
        related = self.RELATED_KEYWORDS.get(keyword.lower(), [])
        search_keywords.extend(related)

        logger.info(f"GitHub scraper searching for: {search_keywords}")

        async with httpx.AsyncClient(
            headers=self.headers,
            timeout=get_settings().scraper_timeout,
            follow_redirects=True,
        ) as client:
            for source_url in self.POPULAR_SOURCES:
                try:
                    response = await client.get(source_url)
                    if response.status_code == 200:
                        content = response.text
                        playlist = M3UParser.parse_content(content)

                        # Filter channels by keywords
                        filtered = [
                            c for c in playlist.channels
                            if any(
                                kw in c.name.lower() or (c.group_title and kw in c.group_title.lower())
                                for kw in search_keywords
                            )
                        ]

                        # Add source metadata
                        for c in filtered:
                            c.extra_metadata["source"] = "github"
                            c.extra_metadata["source_url"] = source_url

                        all_channels.extend(filtered)
                        logger.debug(f"Found {len(filtered)} channels from {source_url}")

                except httpx.TimeoutException:
                    logger.warning(f"Timeout fetching {source_url}")
                except httpx.HTTPStatusError as e:
                    logger.warning(f"HTTP error {e.response.status_code} for {source_url}")
                except Exception as e:
                    logger.error(f"Error fetching {source_url}: {e}")

        # Deduplicate
        unique_channels = deduplicate_channels(all_channels, key="url")
        logger.info(f"GitHub scraper found {len(unique_channels)} unique channels")

        return IPTVPlaylist(channels=unique_channels)
