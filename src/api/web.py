"""IPTV-Tools Web API."""
from datetime import datetime
from typing import List, Optional

from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field

from src.config import get_settings
from src.logging_config import setup_logging, get_logger
from src.storage.database import Database, DBChannel
from src.validator.checker import StreamValidator

# Initialize settings and logging
settings = get_settings()
setup_logging(
    log_file=settings.log_file,
    level=settings.log_level,
    log_to_console=not settings.is_production,
)

logger = get_logger(__name__)

# Initialize database
db = Database(settings.database_url)

app = FastAPI(
    title="IPTV-Tools Web API",
    description="API for searching and managing IPTV channels",
    version="0.2.0",
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChannelResponse(BaseModel):
    """Channel response model."""

    name: str
    url: str
    group_title: Optional[str] = None
    logo: Optional[str] = None
    latency_ms: Optional[float] = None
    last_checked: Optional[datetime] = None
    source: Optional[str] = None


class StatsResponse(BaseModel):
    """Statistics response model."""

    total_channels: int
    valid_channels: int
    last_update: Optional[datetime] = None


class SearchQuery(BaseModel):
    """Search query validation."""

    q: str = Field(..., min_length=1, max_length=100, description="Search keyword")


@app.on_event("startup")
async def startup() -> None:
    """Initialize database on startup."""
    logger.info("Starting up IPTV-Tools API...")
    await db.init_db()
    logger.info(f"Database initialized: {settings.database_url}")


@app.on_event("shutdown")
async def shutdown() -> None:
    """Cleanup on shutdown."""
    logger.info("Shutting down IPTV-Tools API...")


@app.get("/api/stats", response_model=StatsResponse)
async def get_stats() -> StatsResponse:
    """Get database statistics."""
    from sqlalchemy import select, func

    async with db.async_session() as session:
        total = await session.execute(select(func.count(DBChannel.id)))
        valid = await session.execute(
            select(func.count(DBChannel.id)).where(DBChannel.latency_ms.isnot(None))
        )
        last = await session.execute(select(func.max(DBChannel.last_checked)))

        return StatsResponse(
            total_channels=total.scalar() or 0,
            valid_channels=valid.scalar() or 0,
            last_update=last.scalar(),
        )


@app.get("/api/search", response_model=List[ChannelResponse])
async def search_channels(q: str = Query(..., min_length=1, max_length=100)) -> List[ChannelResponse]:
    """Search channels by keyword."""
    logger.info(f"Search request: q={q}")

    try:
        playlist = await db.search_local(q)
    except Exception as e:
        logger.error(f"Search failed: {e}")
        raise HTTPException(status_code=500, detail="Search failed")

    if not playlist.channels:
        logger.warning(f"No channels found for: {q}")
        return []

    return [
        ChannelResponse(
            name=c.name,
            url=c.url,
            group_title=c.group_title,
            logo=c.logo,
            latency_ms=float(c.extra_metadata.get("latency_ms"))
            if c.extra_metadata and c.extra_metadata.get("latency_ms")
            else None,
            last_checked=datetime.utcnow(),
            source=c.extra_metadata.get("source") if c.extra_metadata else None,
        )
        for c in playlist.channels
    ]


@app.get("/api/export")
async def export_m3u(q: str = Query(..., min_length=1, max_length=100)) -> Response:
    """Export search results as M3U file."""
    logger.info(f"Export request: q={q}")

    try:
        playlist = await db.search_local(q)
    except Exception as e:
        logger.error(f"Export failed: {e}")
        raise HTTPException(status_code=500, detail="Export failed")

    if not playlist.channels:
        logger.warning(f"No channels found for export: {q}")
        raise HTTPException(status_code=404, detail="No channels found for export")

    m3u_content = playlist.to_m3u()
    return Response(
        content=m3u_content,
        media_type="application/x-mpegurl",
        headers={"Content-Disposition": f'attachment; filename="iptv_export_{q}.m3u"'},
    )


@app.post("/api/validate")
async def validate_channels(
    urls: List[str] = Field(..., description="List of stream URLs to validate"),
) -> dict:
    """Validate stream URLs."""
    logger.info(f"Validate request: {len(urls)} URLs")

    if not urls:
        return {"valid": [], "invalid": []}

    validator = StreamValidator(
        timeout=settings.validation_timeout,
        max_concurrent=settings.validation_max_concurrent,
    )

    # Create temporary playlist for validation
    from src.core.models import IPTVChannel, IPTVPlaylist

    channels = [IPTVChannel(name=f"Channel {i}", url=url) for i, url in enumerate(urls)]
    playlist = IPTVPlaylist(channels=channels)

    try:
        valid_playlist = await validator.validate_playlist(playlist)
    except Exception as e:
        logger.error(f"Validation failed: {e}")
        raise HTTPException(status_code=500, detail="Validation failed")

    valid_urls = {c.url for c in valid_playlist.channels}

    return {
        "valid": [url for url in urls if url in valid_urls],
        "invalid": [url for url in urls if url not in valid_urls],
    }


if __name__ == "__main__":
    import uvicorn

    logger.info(f"Starting server on {settings.api_host}:{settings.api_port}")
    uvicorn.run(
        app,
        host=settings.api_host,
        port=settings.api_port,
        log_level=settings.log_level.lower(),
    )
