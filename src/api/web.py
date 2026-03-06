from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from typing import List, Optional
from pydantic import BaseModel
from src.storage.database import Database, DBChannel
from src.core.models import IPTVPlaylist
from sqlalchemy import select, func
from datetime import datetime

app = FastAPI(title="IPTV-Tools Web API")
db = Database()

# Enable CORS for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChannelResponse(BaseModel):
    name: str
    url: str
    group_title: Optional[str]
    logo: Optional[str]
    latency_ms: Optional[float]
    last_checked: Optional[datetime]

class StatsResponse(BaseModel):
    total_channels: int
    valid_channels: int
    last_update: Optional[datetime]

@app.on_event("startup")
async def startup():
    await db.init_db()

@app.get("/api/stats", response_model=StatsResponse)
async def get_stats():
    async with db.async_session() as session:
        total = await session.execute(select(func.count(DBChannel.id)))
        valid = await session.execute(select(func.count(DBChannel.id)).where(DBChannel.latency_ms.isnot(None)))
        last = await session.execute(select(func.max(DBChannel.last_checked)))
        
        return {
            "total_channels": total.scalar(),
            "valid_channels": valid.scalar(),
            "last_update": last.scalar()
        }

@app.get("/api/search", response_model=List[ChannelResponse])
async def search_channels(q: str = Query(..., min_length=1)):
    playlist = await db.search_local(q)
    return [
        {
            "name": c.name,
            "url": c.url,
            "group_title": c.group_title,
            "logo": c.logo,
            "latency_ms": float(c.extra_metadata.get("latency_ms")) if c.extra_metadata.get("latency_ms") else None,
            "last_checked": datetime.utcnow() # Simplified for now
        } for c in playlist.channels
    ]

@app.get("/api/export")
async def export_m3u(q: str = Query(..., min_length=1)):
    playlist = await db.search_local(q)
    if not playlist.channels:
        raise HTTPException(status_code=404, detail="No channels found for export")
    
    m3u_content = playlist.to_m3u()
    return Response(content=m3u_content, media_type="application/x-mpegurl", headers={
        "Content-Disposition": f'attachment; filename="iptv_export_{q}.m3u"'
    })

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
