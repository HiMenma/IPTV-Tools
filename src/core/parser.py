import re
from typing import List, Optional
from src.core.models import IPTVChannel, IPTVPlaylist


class M3UParser:
    @staticmethod
    def parse_content(content: str) -> IPTVPlaylist:
        channels = []
        # Split by #EXTINF
        # Use a more careful split that keeps the line together
        inf_blocks = re.split(r'#EXTINF:', content)
        
        for block in inf_blocks[1:]:
            # The block starts with duration and attributes, then a comma, then the name
            # Then the next lines are metadata or the URL
            lines = block.strip().split('\n')
            if not lines:
                continue
            
            first_line = lines[0].strip()
            
            # Find the LAST comma on the first line to separate metadata from name
            # Standard M3U: #EXTINF:duration attributes,Channel Name
            last_comma_idx = first_line.rfind(',')
            
            if last_comma_idx != -1:
                metadata_part = first_line[:last_comma_idx].strip()
                channel_name = first_line[last_comma_idx+1:].strip()
            else:
                metadata_part = first_line
                channel_name = "Unknown"

            # Extract URL (first line that doesn't start with #)
            url = ""
            for line in lines[1:]:
                line = line.strip()
                if line and not line.startswith('#'):
                    url = line
                    break
            
            if not url:
                continue

            # Attributes extraction
            group_title = None
            group_match = re.search(r'group-title="([^"]+)"', metadata_part)
            if group_match:
                group_title = group_match.group(1)
            
            logo = None
            logo_match = re.search(r'tvg-logo="([^"]+)"', metadata_part)
            if logo_match:
                logo = logo_match.group(1)

            channels.append(IPTVChannel(
                name=channel_name,
                url=url,
                group_title=group_title,
                logo=logo
            ))

        return IPTVPlaylist(channels=channels)

    @staticmethod
    def parse_file(file_path: str) -> IPTVPlaylist:
        with open(file_path, "r", encoding="utf-8") as f:
            return M3UParser.parse_content(f.read())
