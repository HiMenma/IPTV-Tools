import httpx
from bs4 import BeautifulSoup
import re
from typing import List, Set
from src.scraper.base import BaseScraper
from src.core.models import IPTVPlaylist, IPTVChannel
from src.core.parser import M3UParser


class WebSearchScraper(BaseScraper):
    def __init__(self):
        # We'll use DuckDuckGo lite (HTML-only) for easy scraping
        self.search_url = "https://html.duckduckgo.com/html/"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }

    async def search(self, keyword: str) -> IPTVPlaylist:
        all_channels = []
        
        # Search for .m3u and .m3u8 files with the keyword
        queries = [
            f"index of m3u {keyword}",
            f"{keyword} iptv m3u8 playlist",
            f"site:github.com {keyword} m3u"
        ]

        async with httpx.AsyncClient(headers=self.headers, timeout=30.0, follow_redirects=True) as client:
            potential_urls: Set[str] = set()
            
            for query in queries:
                try:
                    params = {"q": query}
                    response = await client.get(self.search_url, params=params)
                    if response.status_code == 200:
                        soup = BeautifulSoup(response.text, "html.parser")
                        # Find all links in search results
                        for a in soup.find_all("a", href=True):
                            href = a["href"]
                            # Clean up DDG redirect URLs
                            if "uddg=" in href:
                                match = re.search(r'uddg=([^&]+)', href)
                                if match:
                                    import urllib.parse
                                    href = urllib.parse.unquote(match.group(1))
                            
                            # We only care about potential m3u/txt files or direct streams
                            if href.endswith((".m3u", ".m3u8", ".txt")):
                                potential_urls.add(href)
                except Exception as e:
                    pass

            # Now try to fetch and parse each potential URL
            # To be safe, we only try first 10 new URLs
            for url in list(potential_urls)[:10]:
                try:
                    resp = await client.get(url, timeout=10.0)
                    if resp.status_code == 200:
                        content = resp.text
                        if "#EXTM3U" in content:
                            playlist = M3UParser.parse_content(content)
                            filtered = [
                                c for c in playlist.channels 
                                if keyword.lower() in c.name.lower() or 
                                   (c.group_title and keyword.lower() in c.group_title.lower())
                            ]
                            all_channels.extend(filtered)
                except:
                    pass

        return IPTVPlaylist(channels=all_channels)
