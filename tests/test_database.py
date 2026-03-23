"""Tests for database operations."""
import pytest
from sqlalchemy import select

from src.storage.database import Database, DBChannel
from src.core.models import IPTVChannel, IPTVPlaylist


@pytest.mark.asyncio
class TestDatabase:
    """Test cases for Database class."""

    async def test_init_db(self, test_db: Database) -> None:
        """Test database initialization."""
        # Database should be initialized after fixture setup
        async with test_db.async_session() as session:
            result = await session.execute(select(DBChannel))
            channels = result.scalars().all()
            assert channels is not None

    async def test_save_channels(self, test_db: Database, sample_playlist: IPTVPlaylist) -> None:
        """Test saving channels to database."""
        await test_db.save_channels(sample_playlist)

        async with test_db.async_session() as session:
            result = await session.execute(select(DBChannel))
            channels = result.scalars().all()
            assert len(channels) == 3

    async def test_save_channels_duplicate_url(
        self, test_db: Database, sample_playlist: IPTVPlaylist
    ) -> None:
        """Test saving channels with duplicate URLs (should update, not insert)."""
        # Save initial playlist
        await test_db.save_channels(sample_playlist)

        # Create playlist with one duplicate URL
        duplicate_playlist = IPTVPlaylist(
            channels=[
                IPTVChannel(
                    name="CCTV-5 Updated",
                    url="http://example.com/cctv5.m3u8",  # Same URL
                    group_title="Sports Updated",
                ),
                IPTVChannel(
                    name="New Channel",
                    url="http://example.com/new.m3u8",
                ),
            ]
        )
        await test_db.save_channels(duplicate_playlist)

        async with test_db.async_session() as session:
            result = await session.execute(select(DBChannel))
            channels = result.scalars().all()
            # Should have 4 channels (3 original - 1 duplicate + 2 new)
            assert len(channels) == 4

    async def test_search_local(self, test_db: Database, sample_playlist: IPTVPlaylist) -> None:
        """Test searching local database."""
        await test_db.save_channels(sample_playlist)

        # Search by name
        result = await test_db.search_local("CCTV")
        assert len(result.channels) == 1
        assert result.channels[0].name == "CCTV-5"

        # Search by group
        result = await test_db.search_local("Sports")
        assert len(result.channels) == 2  # CCTV-5 and ESPN

    async def test_search_local_case_insensitive(
        self, test_db: Database, sample_playlist: IPTVPlaylist
    ) -> None:
        """Test case-insensitive search."""
        await test_db.save_channels(sample_playlist)

        result = await test_db.search_local("cctv")
        assert len(result.channels) == 1

        result = await test_db.search_local("bbc")
        assert len(result.channels) == 1

    async def test_search_local_no_results(
        self, test_db: Database, sample_playlist: IPTVPlaylist
    ) -> None:
        """Test search with no results."""
        await test_db.save_channels(sample_playlist)

        result = await test_db.search_local("nonexistent")
        assert len(result.channels) == 0

    async def test_db_channel_from_model(self) -> None:
        """Test DBChannel.from_model method."""
        channel = IPTVChannel(
            name="Test Channel",
            url="http://example.com/test.m3u8",
            group_title="Sports",
            logo="https://example.com/logo.png",
            extra_metadata={"source": "github", "latency_ms": "120"},
        )

        db_channel = DBChannel.from_model(channel)

        assert db_channel.name == "Test Channel"
        assert db_channel.url == "http://example.com/test.m3u8"
        assert db_channel.group_title == "Sports"
        assert db_channel.logo == "https://example.com/logo.png"
        assert db_channel.latency_ms == 120.0

    async def test_db_channel_to_model(self, test_db: Database) -> None:
        """Test DBChannel.to_model method."""
        db_channel = DBChannel(
            name="Test Channel",
            url="http://example.com/test.m3u8",
            group_title="Sports",
            logo="https://example.com/logo.png",
            latency_ms=120.0,
            extra_metadata={"source": "github"},
        )

        channel = db_channel.to_model()

        assert channel.name == "Test Channel"
        assert channel.url == "http://example.com/test.m3u8"
        assert channel.group_title == "Sports"
        assert channel.logo == "https://example.com/logo.png"
        assert channel.extra_metadata["source"] == "github"
        assert channel.extra_metadata["latency_ms"] == "120.0"
