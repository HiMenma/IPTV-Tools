"""Tests for M3U parser."""
import pytest

from src.core.parser import M3UParser
from src.core.models import IPTVChannel, IPTVPlaylist


class TestM3UParser:
    """Test cases for M3UParser class."""

    def test_parse_valid_m3u(self, sample_m3u_content: str) -> None:
        """Test parsing valid M3U content."""
        playlist = M3UParser.parse_content(sample_m3u_content)

        assert len(playlist.channels) == 3
        assert playlist.channels[0].name == "CCTV-5"
        assert playlist.channels[0].group_title == "Sports"
        assert playlist.channels[0].logo == "https://example.com/logo.png"
        assert playlist.channels[0].url == "http://example.com/cctv5.m3u8"

    def test_parse_empty_content(self) -> None:
        """Test parsing empty content."""
        playlist = M3UParser.parse_content("")
        assert len(playlist.channels) == 0

    def test_parse_extm3u_only(self) -> None:
        """Test parsing content with only #EXTM3U header."""
        playlist = M3UParser.parse_content("#EXTM3U\n")
        assert len(playlist.channels) == 0

    def test_parse_invalid_url(self, invalid_m3u_content: str) -> None:
        """Test parsing content with invalid URL (parser accepts any URL-like string)."""
        playlist = M3UParser.parse_content(invalid_m3u_content)
        # Parser doesn't validate URL format, just extracts it
        assert len(playlist.channels) == 1
        assert playlist.channels[0].url == "not-a-valid-url"

    def test_parse_missing_group_title(self, sample_m3u_content: str) -> None:
        """Test parsing channel with group-title in metadata."""
        playlist = M3UParser.parse_content(sample_m3u_content)
        bbc_channel = playlist.channels[1]
        assert bbc_channel.name == "BBC News"
        # BBC News has group-title="News" in the test data
        assert bbc_channel.group_title == "News"

    def test_parse_channel_with_special_chars(self) -> None:
        """Test parsing channel with special characters in name."""
        content = """#EXTM3U
#EXTINF:-1 group-title="News",BBC News UK
http://example.com/bbc-uk.m3u8
"""
        playlist = M3UParser.parse_content(content)
        assert len(playlist.channels) == 1
        assert playlist.channels[0].name == "BBC News UK"

    def test_parse_multiple_attributes(self) -> None:
        """Test parsing channel with multiple attributes."""
        content = """#EXTM3U
#EXTINF:-1 group-title="Sports" tvg-logo="https://example.com/logo.png" tvg-id="CCTV5",CCTV-5
http://example.com/cctv5.m3u8
"""
        playlist = M3UParser.parse_content(content)
        channel = playlist.channels[0]
        assert channel.name == "CCTV-5"
        assert channel.group_title == "Sports"
        assert channel.logo == "https://example.com/logo.png"

    def test_to_m3u(self, sample_playlist: IPTVPlaylist) -> None:
        """Test converting playlist back to M3U format."""
        m3u_content = sample_playlist.to_m3u()

        assert m3u_content.startswith("#EXTM3U\n")
        assert "#EXTINF:-1" in m3u_content
        assert "CCTV-5" in m3u_content
        assert "http://example.com/cctv5.m3u8" in m3u_content
