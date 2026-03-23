"""Database module for IPTV-Tools."""
from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    Index,
    Integer,
    JSON,
    String,
    select,
    func,
)
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from src.config import get_settings
from src.core.models import IPTVChannel, IPTVPlaylist
from src.logging_config import get_logger

logger = get_logger(__name__)
Base = declarative_base()


class DBChannel(Base):
    """Database model for IPTV channels."""

    __tablename__ = "channels"
    __table_args__ = (
        Index("idx_channels_name", "name"),
        Index("idx_channels_group_title", "group_title"),
        Index("idx_channels_last_checked", "last_checked"),
        Index("idx_channels_is_valid", "is_valid"),
        Index("idx_channels_source", "extra_metadata"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False, index=True)
    url = Column(String, unique=True, nullable=False, index=True)
    group_title = Column(String, index=True)
    logo = Column(String, nullable=True)
    latency_ms = Column(Float, nullable=True)
    is_valid = Column(Boolean, default=True)
    last_checked = Column(DateTime, default=datetime.utcnow, index=True)
    extra_metadata = Column(JSON, nullable=True)

    @classmethod
    def from_model(cls, channel: IPTVChannel) -> "DBChannel":
        """
        Create DBChannel from IPTVChannel model.

        Args:
            channel: IPTVChannel instance

        Returns:
            DBChannel instance
        """
        latency = channel.extra_metadata.get("latency_ms")
        return cls(
            name=channel.name,
            url=channel.url,
            group_title=channel.group_title,
            logo=channel.logo,
            latency_ms=float(latency) if latency else None,
            extra_metadata=channel.extra_metadata,
            last_checked=datetime.utcnow(),
        )

    def to_model(self) -> IPTVChannel:
        """
        Convert DBChannel to IPTVChannel model.

        Returns:
            IPTVChannel instance
        """
        metadata = dict(self.extra_metadata) if self.extra_metadata else {}
        if self.latency_ms:
            metadata["latency_ms"] = str(self.latency_ms)
        return IPTVChannel(
            name=self.name,
            url=self.url,
            group_title=self.group_title,
            logo=self.logo,
            extra_metadata=metadata,
        )


class Database:
    """Database manager for IPTV-Tools."""

    def __init__(self, db_url: Optional[str] = None):
        """
        Initialize database connection.

        Args:
            db_url: Database URL (default: from settings)
        """
        settings = get_settings()
        self.db_url = db_url or settings.database_url
        self.engine = create_async_engine(self.db_url, echo=False)
        self.async_session = sessionmaker(
            self.engine, expire_on_commit=False, class_=AsyncSession
        )
        logger.debug(f"Database initialized: {self.db_url}")

    async def init_db(self) -> None:
        """Initialize database schema."""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database schema initialized")

    async def save_channels(self, playlist: IPTVPlaylist) -> None:
        """
        Save channels to database (upsert by URL).

        Args:
            playlist: IPTVPlaylist to save
        """
        async with self.async_session() as session:
            async with session.begin():
                for channel in playlist.channels:
                    stmt = select(DBChannel).where(DBChannel.url == channel.url)
                    result = await session.execute(stmt)
                    existing = result.scalars().first()

                    if existing:
                        # Update existing
                        existing.name = channel.name
                        existing.group_title = channel.group_title
                        existing.logo = channel.logo
                        if channel.extra_metadata.get("latency_ms"):
                            existing.latency_ms = float(
                                channel.extra_metadata["latency_ms"]
                            )
                        existing.last_checked = datetime.utcnow()
                        existing.extra_metadata = channel.extra_metadata
                    else:
                        # Insert new
                        session.add(DBChannel.from_model(channel))

        logger.debug(f"Saved {len(playlist.channels)} channels to database")

    async def search_local(self, keyword: str) -> IPTVPlaylist:
        """
        Search channels in local database by keyword.

        Args:
            keyword: Search keyword

        Returns:
            IPTVPlaylist with matching channels
        """
        async with self.async_session() as session:
            stmt = select(DBChannel).where(
                (DBChannel.name.ilike(f"%{keyword}%"))
                | (DBChannel.group_title.ilike(f"%{keyword}%"))
            )
            result = await session.execute(stmt)
            db_channels = result.scalars().all()

        logger.debug(f"Found {len(db_channels)} channels for '{keyword}'")
        return IPTVPlaylist(channels=[db.to_model() for db in db_channels])

    async def get_stats(self) -> dict:
        """
        Get database statistics.

        Returns:
            Dictionary with statistics
        """
        async with self.async_session() as session:
            total_result = await session.execute(select(func.count(DBChannel.id)))
            total = total_result.scalar() or 0

            valid_result = await session.execute(
                select(func.count(DBChannel.id)).where(DBChannel.latency_ms.isnot(None))
            )
            valid = valid_result.scalar() or 0

            last_result = await session.execute(
                select(func.max(DBChannel.last_checked))
            )
            last_update = last_result.scalar()

        return {
            "total_channels": total,
            "valid_channels": valid,
            "last_update": last_update,
        }
