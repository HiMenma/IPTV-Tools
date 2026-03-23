"""Scheduler module for automated tasks."""
import asyncio
from datetime import datetime
from typing import Optional, Callable, Awaitable

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from src.config import get_settings
from src.logging_config import get_logger
from src.services.channel_service import ChannelService
from src.storage.database import Database
from src.validator.checker import StreamValidator

logger = get_logger(__name__)


class ChannelScheduler:
    """Scheduler for automated channel maintenance tasks."""

    def __init__(self, channel_service: ChannelService) -> None:
        """
        Initialize channel scheduler.

        Args:
            channel_service: ChannelService instance for operations
        """
        self.channel_service = channel_service
        self.scheduler = AsyncIOScheduler()
        self.settings = get_settings()
        logger.info("ChannelScheduler initialized")

    def start(self) -> None:
        """Start the scheduler."""
        if not self.settings.enable_scheduler:
            logger.info("Scheduler disabled in settings")
            return

        # Re-validate channels periodically
        self.scheduler.add_job(
            self._revalidate_channels,
            IntervalTrigger(hours=self.settings.revalidate_interval_hours),
            id="revalidate",
            name="Re-validate channels",
            replace_existing=True,
        )

        # Update popular channels daily
        self.scheduler.add_job(
            self._update_popular_channels,
            CronTrigger(hour=3, minute=0),  # 3 AM daily
            id="update_popular",
            name="Update popular channels",
            replace_existing=True,
        )

        # Log statistics weekly
        self.scheduler.add_job(
            self._log_statistics,
            CronTrigger(day_of_week="mon", hour=8, minute=0),  # Monday 8 AM
            id="log_stats",
            name="Log statistics",
            replace_existing=True,
        )

        self.scheduler.start()
        logger.info(f"Scheduler started (enable_scheduler={self.settings.enable_scheduler})")

    def stop(self) -> None:
        """Stop the scheduler."""
        self.scheduler.shutdown()
        logger.info("Scheduler stopped")

    async def _revalidate_channels(self) -> None:
        """Re-validate channels that haven't been checked recently."""
        logger.info("Starting channel re-validation...")

        db = Database()
        await db.init_db()

        # Get channels needing re-validation
        from sqlalchemy import select
        from src.storage.database import DBChannel
        from datetime import timedelta

        cutoff = datetime.utcnow() - timedelta(hours=self.settings.revalidate_interval_hours)

        async with db.async_session() as session:
            stmt = select(DBChannel).where(
                (DBChannel.last_checked < cutoff) | (DBChannel.last_checked.is_(None))
            ).limit(500)  # Limit to avoid overwhelming
            result = await session.execute(stmt)
            channels = result.scalars().all()

        if not channels:
            logger.info("No channels need re-validation")
            return

        logger.info(f"Re-validating {len(channels)} channels...")

        validator = StreamValidator()
        from src.core.models import IPTVPlaylist

        playlist = IPTVPlaylist(channels=[db.to_model() for db in channels])
        valid_playlist = await validator.validate_playlist(playlist)

        # Save results
        await db.save_channels(valid_playlist)

        logger.info(f"Re-validation complete: {len(valid_playlist.channels)}/{len(channels)} valid")

    async def _update_popular_channels(self) -> None:
        """Update popular channel categories."""
        logger.info("Updating popular channels...")

        popular_keywords = ["Sports", "News", "Movies", "CCTV", "BBC", "CNN"]

        for keyword in popular_keywords:
            try:
                logger.info(f"Updating channels for: {keyword}")
                await self.channel_service.search(keyword, validate=False)
                await asyncio.sleep(1)  # Rate limiting
            except Exception as e:
                logger.error(f"Failed to update {keyword}: {e}")

        logger.info("Popular channel update complete")

    async def _log_statistics(self) -> None:
        """Log database statistics."""
        stats = await self.channel_service.get_stats()
        logger.info(
            f"Database Statistics: "
            f"total={stats['total_channels']}, "
            f"valid={stats['valid_channels']}, "
            f"last_update={stats['last_update']}"
        )


def create_scheduler(channel_service: Optional[ChannelService] = None) -> ChannelScheduler:
    """
    Create and start scheduler.

    Args:
        channel_service: Optional ChannelService instance

    Returns:
        ChannelScheduler instance
    """
    if channel_service is None:
        db = Database()
        asyncio.run(db.init_db())
        scrapers = []  # No scrapers for scheduled tasks
        validator = StreamValidator()
        channel_service = ChannelService(database=db, scrapers=scrapers, validator=validator)

    scheduler = ChannelScheduler(channel_service)
    scheduler.start()
    return scheduler


if __name__ == "__main__":
    # Run scheduler standalone
    import signal
    import sys

    def signal_handler(sig, frame):
        logger.info("Shutting down scheduler...")
        scheduler.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)

    scheduler = create_scheduler()
    logger.info("Scheduler running. Press Ctrl+C to stop.")

    # Keep running
    while True:
        asyncio.run(asyncio.sleep(1))
