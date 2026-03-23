"""Service layer for channel operations."""
import asyncio
import logging
from typing import List, Optional

from src.core.models import IPTVChannel, IPTVPlaylist
from src.scraper.base import BaseScraper
from src.storage.database import Database
from src.validator.checker import StreamValidator
from src.utils import deduplicate_channels, filter_channels_by_keywords
from src.exceptions import ScraperError, DatabaseError, ValidationError
from src.logging_config import get_logger

logger = get_logger(__name__)


class ChannelService:
    """Centralized service for channel operations."""

    def __init__(
        self,
        database: Database,
        scrapers: Optional[List[BaseScraper]] = None,
        validator: Optional[StreamValidator] = None,
    ) -> None:
        """
        Initialize channel service.

        Args:
            database: Database instance for persistence
            scrapers: List of scraper instances (optional)
            validator: Stream validator instance (optional)
        """
        self.database = database
        self.scrapers = scrapers or []
        self.validator = validator
        self._logger = get_logger(__name__)

    async def search(
        self,
        keyword: str,
        use_local: bool = False,
        validate: bool = False,
        on_progress: Optional[callable] = None,
    ) -> IPTVPlaylist:
        """
        Search for channels by keyword.

        Args:
            keyword: Search keyword
            use_local: If True, search only local database
            validate: If True, validate stream availability
            on_progress: Optional callback for progress updates

        Returns:
            Playlist of matching channels
        """
        self._logger.info(f"Searching for '{keyword}' (local={use_local}, validate={validate})")

        if use_local:
            return await self._search_local(keyword)

        playlist = await self._aggregate_search(keyword)

        if not playlist.channels:
            self._logger.warning(f"No channels found for '{keyword}'")
            return playlist

        if validate and self.validator:
            self._logger.info(f"Validating {len(playlist.channels)} streams...")
            playlist = await self._validate_playlist(playlist, on_progress)

        # Save to database
        try:
            await self.database.save_channels(playlist)
            self._logger.info(f"Saved {len(playlist.channels)} channels to database")
        except Exception as e:
            self._logger.error(f"Failed to save channels: {e}")
            raise DatabaseError(f"Failed to save channels: {e}")

        return playlist

    async def _search_local(self, keyword: str) -> IPTVPlaylist:
        """Search local database only."""
        try:
            self._logger.debug(f"Searching local database for '{keyword}'")
            return await self.database.search_local(keyword)
        except Exception as e:
            self._logger.error(f"Database search failed: {e}")
            raise DatabaseError(f"Database search failed: {e}")

    async def _aggregate_search(self, keyword: str) -> IPTVPlaylist:
        """Aggregate results from all scrapers."""
        if not self.scrapers:
            self._logger.warning("No scrapers configured")
            return IPTVPlaylist()

        all_channels: List[IPTVChannel] = []

        # Run all scrapers in parallel
        tasks = [scraper.search(keyword) for scraper in self.scrapers]
        try:
            results = await asyncio.gather(*tasks, return_exceptions=True)

            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    self._logger.error(f"Scraper {self.scrapers[i].__class__.__name__} failed: {result}")
                    continue
                all_channels.extend(result.channels)

        except Exception as e:
            self._logger.error(f"Aggregated search failed: {e}")
            raise ScraperError(f"Aggregated search failed: {e}")

        # Deduplicate by URL
        unique_channels = deduplicate_channels(all_channels, key="url")
        self._logger.info(f"Found {len(unique_channels)} unique channels from {len(all_channels)} total")

        return IPTVPlaylist(channels=unique_channels)

    async def _validate_playlist(
        self,
        playlist: IPTVPlaylist,
        on_progress: Optional[callable] = None,
    ) -> IPTVPlaylist:
        """Validate playlist streams."""
        if not self.validator:
            self._logger.warning("No validator configured, skipping validation")
            return playlist

        try:
            return await self.validator.validate_playlist(playlist, on_progress=on_progress)
        except Exception as e:
            self._logger.error(f"Validation failed: {e}")
            raise ValidationError(f"Validation failed: {e}")

    async def get_stats(self) -> dict:
        """
        Get database statistics.

        Returns:
            Dictionary with statistics
        """
        from sqlalchemy import select, func
        from src.storage.database import DBChannel
        from datetime import datetime

        async with self.database.async_session() as session:
            total_result = await session.execute(select(func.count(DBChannel.id)))
            total = total_result.scalar() or 0

            valid_result = await session.execute(
                select(func.count(DBChannel.id)).where(DBChannel.latency_ms.isnot(None))
            )
            valid = valid_result.scalar() or 0

            last_result = await session.execute(select(func.max(DBChannel.last_checked)))
            last_update = last_result.scalar()

        return {
            "total_channels": total,
            "valid_channels": valid,
            "last_update": last_update.isoformat() if last_update else None,
        }
