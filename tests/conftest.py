"""Test fixtures for IPTV-Tools."""
import asyncio
import pytest
from pathlib import Path

from src.storage.database import Database, DBChannel
from src.core.models import IPTVChannel, IPTVPlaylist
from src.config import Settings


@pytest.fixture
def sample_m3u_content() -> str:
    """Sample M3U content for testing."""
    return """#EXTM3U
#EXTINF:-1 group-title="Sports" tvg-logo="https://example.com/logo.png",CCTV-5
http://example.com/cctv5.m3u8
#EXTINF:-1 group-title="News",BBC News
http://example.com/bbc.m3u8
#EXTINF:-1 group-title="Sports" tvg-logo="https://example.com/espn.png",ESPN
http://example.com/espn.m3u8
"""


@pytest.fixture
def empty_m3u_content() -> str:
    """Empty M3U content."""
    return "#EXTM3U\n"


@pytest.fixture
def invalid_m3u_content() -> str:
    """Invalid M3U content."""
    return """#EXTM3U
#EXTINF:-1,Test Channel
not-a-valid-url
"""


@pytest.fixture
def sample_channels() -> list[IPTVChannel]:
    """Sample IPTV channels for testing."""
    return [
        IPTVChannel(
            name="CCTV-5",
            url="http://example.com/cctv5.m3u8",
            group_title="Sports",
            logo="https://example.com/logo.png",
            extra_metadata={"source": "github"},
        ),
        IPTVChannel(
            name="BBC News",
            url="http://example.com/bbc.m3u8",
            group_title="News",
            extra_metadata={"source": "iptv-org"},
        ),
        IPTVChannel(
            name="ESPN",
            url="http://example.com/espn.m3u8",
            group_title="Sports",
            logo="https://example.com/espn.png",
            extra_metadata={"source": "web-search"},
        ),
    ]


@pytest.fixture
def sample_playlist(sample_channels: list[IPTVChannel]) -> IPTVPlaylist:
    """Sample IPTV playlist for testing."""
    return IPTVPlaylist(channels=sample_channels)


@pytest.fixture
async def test_db() -> Database:
    """In-memory SQLite database for testing."""
    db = Database("sqlite+aiosqlite:///:memory:")
    await db.init_db()
    yield db
    # Cleanup is automatic for in-memory database


@pytest.fixture
def test_settings() -> Settings:
    """Test settings with overridden values."""
    return Settings(
        database_url="sqlite+aiosqlite:///:memory:",
        validation_timeout=5.0,
        validation_max_concurrent=10,
        log_level="DEBUG",
    )


@pytest.fixture
def temp_m3u_file(tmp_path: Path, sample_m3u_content: str) -> Path:
    """Temporary M3U file for testing."""
    file_path = tmp_path / "test.m3u"
    file_path.write_text(sample_m3u_content, encoding="utf-8")
    return file_path
