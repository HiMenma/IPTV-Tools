import json
from src.core.models import IPTVPlaylist


class Exporter:
    @staticmethod
    def to_m3u(playlist: IPTVPlaylist, file_path: str):
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(playlist.to_m3u())

    @staticmethod
    def to_json(playlist: IPTVPlaylist, file_path: str):
        data = []
        for channel in playlist.channels:
            data.append({
                "name": channel.name,
                "url": channel.url,
                "group_title": channel.group_title,
                "logo": channel.logo,
                "extra_metadata": channel.extra_metadata
            })
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
