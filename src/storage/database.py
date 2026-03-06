from sqlalchemy import String, Float, JSON, DateTime, Boolean, Column, Integer
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.future import select
from datetime import datetime
import os
from typing import List, Optional
from src.core.models import IPTVChannel, IPTVPlaylist

Base = declarative_base()

class DBChannel(Base):
    __tablename__ = "channels"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    url = Column(String, unique=True, nullable=False)
    group_title = Column(String)
    logo = Column(String)
    latency_ms = Column(Float)
    is_valid = Column(Boolean, default=True)
    last_checked = Column(DateTime, default=datetime.utcnow)
    extra_metadata = Column(JSON)

    @classmethod
    def from_model(cls, channel: IPTVChannel):
        latency = channel.extra_metadata.get("latency_ms")
        return cls(
            name=channel.name,
            url=channel.url,
            group_title=channel.group_title,
            logo=channel.logo,
            latency_ms=float(latency) if latency else None,
            extra_metadata=channel.extra_metadata,
            last_checked=datetime.utcnow()
        )

    def to_model(self) -> IPTVChannel:
        metadata = self.extra_metadata or {}
        if self.latency_ms:
            metadata["latency_ms"] = str(self.latency_ms)
        return IPTVChannel(
            name=self.name,
            url=self.url,
            group_title=self.group_title,
            logo=self.logo,
            extra_metadata=metadata
        )

class Database:
    def __init__(self, db_url: str = "sqlite+aiosqlite:///iptv.db"):
        self.engine = create_async_engine(db_url, echo=False)
        self.async_session = sessionmaker(
            self.engine, expire_on_commit=False, class_=AsyncSession
        )

    async def init_db(self):
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def save_channels(self, playlist: IPTVPlaylist):
        async with self.async_session() as session:
            async with session.begin():
                for channel in playlist.channels:
                    # Check if already exists to avoid duplicates
                    stmt = select(DBChannel).where(DBChannel.url == channel.url)
                    result = await session.execute(stmt)
                    existing = result.scalars().first()
                    
                    if existing:
                        # Update existing
                        existing.name = channel.name
                        existing.group_title = channel.group_title
                        existing.logo = channel.logo
                        existing.latency_ms = float(channel.extra_metadata.get("latency_ms")) if channel.extra_metadata.get("latency_ms") else existing.latency_ms
                        existing.last_checked = datetime.utcnow()
                        existing.extra_metadata = channel.extra_metadata
                    else:
                        # Add new
                        session.add(DBChannel.from_model(channel))
                await session.commit()

    async def search_local(self, keyword: str) -> IPTVPlaylist:
        async with self.async_session() as session:
            stmt = select(DBChannel).where(
                (DBChannel.name.ilike(f"%{keyword}%")) | 
                (DBChannel.group_title.ilike(f"%{keyword}%"))
            )
            result = await session.execute(stmt)
            db_channels = result.scalars().all()
            return IPTVPlaylist(channels=[db.to_model() for db in db_channels])
