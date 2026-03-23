"""Tests for IPTV channel and playlist models."""
import pytest

from src.core.models import IPTVChannel, IPTVPlaylist


class TestIPTVChannel:
    """Test cases for IPTVChannel dataclass."""

    def test_create_channel_minimal(self) -> None:
        """Test creating channel with minimal attributes."""
        channel = IPTVChannel(name="Test Channel", url="http://example.com/stream.m3u8")

        assert channel.name == "Test Channel"
        assert channel.url == "http://example.com/stream.m3u8"
        assert channel.group_title is None
        assert channel.logo is None
        assert channel.extra_metadata == {}

    def test_create_channel_full(self) -> None:
        """Test creating channel with all attributes."""
        channel = IPTVChannel(
            name="CCTV-5",
            url="http://example.com/cctv5.m3u8",
            group_title="Sports",
            logo="https://example.com/logo.png",
            extra_metadata={"source": "github", "latency_ms": "120"},
        )

        assert channel.name == "CCTV-5"
        assert channel.url == "http://example.com/cctv5.m3u8"
        assert channel.group_title == "Sports"
        assert channel.logo == "https://example.com/logo.png"
        assert channel.extra_metadata["source"] == "github"
        assert channel.extra_metadata["latency_ms"] == "120"

    def test_to_m3u_line_minimal(self) -> None:
        """Test converting minimal channel to M3U line."""
        channel = IPTVChannel(name="Test", url="http://example.com/test.m3u8")
        m3u_line = channel.to_m3u_line()

        assert m3u_line == '#EXTINF:-1,Test\nhttp://example.com/test.m3u8'

    def test_to_m3u_line_with_group(self) -> None:
        """Test converting channel with group to M3U line."""
        channel = IPTVChannel(
            name="Test",
            url="http://example.com/test.m3u8",
            group_title="Sports",
        )
        m3u_line = channel.to_m3u_line()

        assert 'group-title="Sports"' in m3u_line
        assert "Test" in m3u_line

    def test_to_m3u_line_with_logo(self) -> None:
        """Test converting channel with logo to M3U line."""
        channel = IPTVChannel(
            name="Test",
            url="http://example.com/test.m3u8",
            logo="https://example.com/logo.png",
        )
        m3u_line = channel.to_m3u_line()

        assert 'tvg-logo="https://example.com/logo.png"' in m3u_line

    def test_to_m3u_line_with_metadata(self) -> None:
        """Test converting channel with extra metadata to M3U line."""
        channel = IPTVChannel(
            name="Test",
            url="http://example.com/test.m3u8",
            extra_metadata={"source": "github", "latency_ms": "100"},
        )
        m3u_line = channel.to_m3u_line()

        assert 'source="github"' in m3u_line
        assert 'latency_ms="100"' in m3u_line


class TestIPTVPlaylist:
    """Test cases for IPTVPlaylist dataclass."""

    def test_create_empty_playlist(self) -> None:
        """Test creating empty playlist."""
        playlist = IPTVPlaylist()

        assert len(playlist.channels) == 0

    def test_create_playlist_with_channels(
        self, sample_channels: list[IPTVChannel]
    ) -> None:
        """Test creating playlist with channels."""
        playlist = IPTVPlaylist(channels=sample_channels)

        assert len(playlist.channels) == 3
        assert playlist.channels[0].name == "CCTV-5"

    def test_to_m3u_empty(self) -> None:
        """Test converting empty playlist to M3U."""
        playlist = IPTVPlaylist()
        m3u_content = playlist.to_m3u()

        assert m3u_content == "#EXTM3U\n"

    def test_to_m3u_with_channels(self, sample_playlist: IPTVPlaylist) -> None:
        """Test converting playlist with channels to M3U."""
        m3u_content = sample_playlist.to_m3u()

        assert m3u_content.startswith("#EXTM3U\n")
        assert m3u_content.count("#EXTINF:-1") == 3
        assert "CCTV-5" in m3u_content
        assert "BBC News" in m3u_content
        assert "ESPN" in m3u_content
