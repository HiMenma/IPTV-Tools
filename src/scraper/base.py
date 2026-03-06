from abc import ABC, abstractmethod
from typing import List
from src.core.models import IPTVPlaylist


class BaseScraper(ABC):
    @abstractmethod
    async def search(self, keyword: str) -> IPTVPlaylist:
        """Search for IPTV playlists or streams based on keyword."""
        pass
