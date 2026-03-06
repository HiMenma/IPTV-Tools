import httpx
from typing import List
from src.scraper.base import BaseScraper
from src.core.models import IPTVPlaylist, IPTVChannel


class IPTVOrgScraper(BaseScraper):
    def __init__(self):
        self.streams_url = "https://iptv-org.github.io/api/streams.json"
        # We might also want channel metadata for better naming
        self.channels_url = "https://iptv-org.github.io/api/channels.json"

    async def search(self, keyword: str) -> IPTVPlaylist:
        all_channels = []
        kw_lower = keyword.lower()

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                # For speed and to avoid massive downloads, we search streams
                # Note: streams.json can be large (~15-20MB)
                response = await client.get(self.streams_url)
                if response.status_code == 200:
                    streams = response.json()
                    
                    # Also try to get channel names if needed, but for now 
                    # we search the 'channel' ID or URL
                    for stream in streams:
                        channel_id = stream.get("channel")
                        url = stream.get("url", "")
                        
                        if not channel_id:
                            channel_id = "Unknown"
                        
                        if kw_lower in channel_id.lower() or kw_lower in url.lower():
                            all_channels.append(IPTVChannel(
                                name=channel_id,
                                url=url,
                                group_title="IPTV-org"
                            ))
            except Exception as e:
                print(f"Error searching IPTV-org: {e}")

        return IPTVPlaylist(channels=all_channels)
