import httpx
import asyncio
import time
from typing import List, Optional, Tuple
from src.core.models import IPTVChannel, IPTVPlaylist


class StreamValidator:
    def __init__(self, timeout: float = 10.0, max_concurrent: int = 50):
        self.timeout = timeout
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }

    async def validate_stream(self, channel: IPTVChannel) -> Tuple[IPTVChannel, bool, float, Optional[str]]:
        """
        Validates a single stream.
        Returns: (channel, is_valid, latency, error_message)
        """
        async with self.semaphore:
            start_time = time.perf_counter()
            try:
                async with httpx.AsyncClient(headers=self.headers, timeout=self.timeout, follow_redirects=True) as client:
                    # We use a HEAD request first as it's faster
                    response = await client.head(channel.url)
                    
                    # Some servers don't support HEAD, so if it fails or returns error, try GET with a tiny range
                    if response.status_code >= 400:
                        response = await client.get(channel.url, headers={"Range": "bytes=0-1024"})
                    
                    latency = (time.perf_counter() - start_time) * 1000
                    
                    if response.status_code < 400:
                        # Extract some basic info like content-type
                        content_type = response.headers.get("Content-Type", "unknown")
                        channel.extra_metadata["content_type"] = content_type
                        channel.extra_metadata["latency_ms"] = f"{latency:.2f}"
                        return channel, True, latency, None
                    else:
                        return channel, False, latency, f"HTTP {response.status_code}"
            except Exception as e:
                latency = (time.perf_counter() - start_time) * 1000
                return channel, False, latency, str(e)

    async def validate_playlist(self, playlist: IPTVPlaylist, on_progress=None) -> IPTVPlaylist:
        """
        Validates all channels in a playlist concurrently.
        """
        tasks = []
        for channel in playlist.channels:
            tasks.append(self.validate_stream(channel))
        
        valid_channels = []
        
        # Using gather to run all validation tasks
        results = await asyncio.gather(*tasks)
        
        for channel, is_valid, latency, error in results:
            if is_valid:
                valid_channels.append(channel)
            if on_progress:
                on_progress(channel, is_valid, latency, error)
        
        return IPTVPlaylist(channels=valid_channels)
