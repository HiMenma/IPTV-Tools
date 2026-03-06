import httpx
from typing import List, Optional
from src.scraper.base import BaseScraper
from src.core.models import IPTVPlaylist, IPTVChannel
from src.core.parser import M3UParser
import os
from dotenv import load_dotenv

load_dotenv()

class GitHubScraper(BaseScraper):
    def __init__(self, token: Optional[str] = None):
        self.token = token or os.getenv("GITHUB_TOKEN")
        self.headers = {
            "User-Agent": "IPTV-Tools-Scraper"
        }
        if self.token:
            self.headers["Authorization"] = f"token {self.token}"
            
        # Greatly expanded list of high-quality IPTV source files
        self.popular_sources = [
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
            "https://raw.githubusercontent.com/Tiptipti/Live/master/live.m3u"
        ]

    async def search(self, keyword: str) -> IPTVPlaylist:
        all_channels = []
        
        # If searching for F1, also search for related high-probability keywords
        search_keywords = [keyword.lower()]
        if keyword.lower() in ["f1", "formula 1", "formula1"]:
            search_keywords.extend(["formula", "sky sports f1", "bein sports", "espn", "star sports"])

        async with httpx.AsyncClient(headers=self.headers, timeout=30.0, follow_redirects=True) as client:
            for source_url in self.popular_sources:
                try:
                    response = await client.get(source_url)
                    if response.status_code == 200:
                        content = response.text
                        playlist = M3UParser.parse_content(content)
                        
                        # Filter channels by any of the related keywords
                        filtered_channels = []
                        for c in playlist.channels:
                            match_found = False
                            for kw in search_keywords:
                                if kw in c.name.lower() or (c.group_title and kw in c.group_title.lower()):
                                    match_found = True
                                    break
                            if match_found:
                                filtered_channels.append(c)
                        
                        all_channels.extend(filtered_channels)
                except Exception as e:
                    # Skip failing sources silently in multi-source search
                    pass

        # Remove duplicates based on URL
        unique_channels = {}
        for channel in all_channels:
            if channel.url not in unique_channels:
                unique_channels[channel.url] = channel
                
        return IPTVPlaylist(channels=list(unique_channels.values()))
