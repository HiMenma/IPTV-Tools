"""Web search scraper for discovering IPTV sources."""
import re
import urllib.parse
from typing import List, Set

import httpx
from bs4 import BeautifulSoup

from src.config import get_settings
from src.core.models import IPTVChannel, IPTVPlaylist
from src.core.parser import M3UParser
from src.logging_config import get_logger
from src.scraper.base import BaseScraper
from src.utils import deduplicate_channels

logger = get_logger(__name__)


class WebSearchScraper(BaseScraper):
    """Scraper that uses web search to discover IPTV sources."""

    SEARCH_URL = "https://html.duckduckgo.com/html/"

    def __init__(self) -> None:
        """Initialize web search scraper."""
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        logger.debug("WebSearchScraper initialized")

    async def search(self, keyword: str) -> IPTVPlaylist:
        """
        Search for IPTV channels by keyword using web search.

        Args:
            keyword: Search keyword

        Returns:
            IPTVPlaylist with matching channels
        """
        all_channels: List[IPTVChannel] = []

        # Search queries for discovering M3U/M3U8 files
        queries = [
            f"index of m3u {keyword}",
            f"{keyword} iptv m3u8 playlist",
            f"site:github.com {keyword} m3u",
        ]

        logger.info(f"Web search scraper searching for: {keyword}")

        async with httpx.AsyncClient(
            headers=self.headers,
            timeout=get_settings().scraper_timeout,
            follow_redirects=True,
        ) as client:
            potential_urls: Set[str] = set()

            # Search for potential URLs
            for query in queries:
                try:
                    params = {"q": query}
                    response = await client.get(self.SEARCH_URL, params=params)
                    if response.status_code == 200:
                        soup = BeautifulSoup(response.text, "html.parser")
                        for a in soup.find_all("a", href=True):
                            href = a["href"]
                            # Clean up DDG redirect URLs
                            if "uddg=" in href:
                                match = re.search(r"uddg=([^&]+)", href)
                                if match:
                                    href = urllib.parse.unquote(match.group(1))

                            if href.endswith((".m3u", ".m3u8", ".txt")):
                                potential_urls.add(href)

                except httpx.TimeoutException:
                    logger.warning(f"Timeout searching for: {query}")
                except Exception as e:
                    logger.debug(f"Search error for {query}: {e}")

            logger.info(f"Found {len(potential_urls)} potential URLs")

            # Fetch and parse each potential URL (limit to first 10)
            for url in list(potential_urls)[: get_settings().max_web_search_results]:
                try:
                    resp = await client.get(url, timeout=10.0)
                    if resp.status_code == 200:
                        content = resp.text
                        if "#EXTM3U" in content:
                            playlist = M3UParser.parse_content(content)
                            filtered = [
                                c
                                for c in playlist.channels
                                if keyword.lower() in c.name.lower()
                                or (c.group_title and keyword.lower() in c.group_title.lower())
                            ]
                            for c in filtered:
                                c.extra_metadata["source"] = "web-search"
                                c.extra_metadata["source_url"] = url
                            all_channels.extend(filtered)
                            logger.debug(f"Found {len(filtered)} channels from {url}")

                except httpx.TimeoutException:
                    logger.warning(f"Timeout fetching {url}")
                except Exception as e:
                    logger.debug(f"Error fetching {url}: {e}")

        # Deduplicate
        unique_channels = deduplicate_channels(all_channels, key="url")
        logger.info(f"Web search scraper found {len(unique_channels)} unique channels")

        return IPTVPlaylist(channels=unique_channels)
