from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class IPTVChannel:
    name: str
    url: str
    group_title: Optional[str] = None
    logo: Optional[str] = None
    extra_metadata: Dict[str, str] = field(default_factory=dict)

    def to_m3u_line(self) -> str:
        metadata = ""
        if self.group_title:
            metadata += f' group-title="{self.group_title}"'
        if self.logo:
            metadata += f' tvg-logo="{self.logo}"'
        for key, value in self.extra_metadata.items():
            metadata += f' {key}="{value}"'

        return f'#EXTINF:-1{metadata},{self.name}\n{self.url}'


@dataclass
class IPTVPlaylist:
    channels: List[IPTVChannel] = field(default_factory=list)

    def to_m3u(self) -> str:
        content = "#EXTM3U\n"
        for channel in self.channels:
            content += f"{channel.to_m3u_line()}\n"
        return content
