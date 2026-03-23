# IPTV-Tools Collection

A comprehensive toolset for searching, parsing, validating, and managing IPTV sources (m3u, m3u8).

## 🚀 Current Progress

### Phase 1: Foundation
- ✅ Multi-source scraper (GitHub, IPTV-org, DuckDuckGo)
- ✅ Robust regex-based M3U/M3U8 parser
- ✅ CLI interface with search and parse commands

### Phase 2: Reliability
- ✅ Async stream validation (latency checking, availability verification)
- ✅ Multi-keyword expansion (e.g., searching "F1" also checks for "Sky Sports F1")

### Phase 3: Persistence
- ✅ SQLite database integration via SQLAlchemy + aiosqlite
- ✅ Local search capabilities for cached results

### Phase 4: Source Tracking (New!)
- ✅ Channel source tracking (github/iptv-org/web-search)
- ✅ Web UI source filter
- ✅ API support for source metadata

## 🛠 Usage Instructions

### Installation
```bash
uv pip install -r requirements.txt
```

### Search Channels
Search across multiple sources and optionally validate the streams:
```bash
PYTHONPATH=. uv run python src/main.py search "Sports" --check
```

### Export Search Results
Save search results directly to an M3U file:
```bash
PYTHONPATH=. uv run python src/main.py search "News" -o results.m3u
```

### Search Local Cache
Search only the local database for faster results:
```bash
PYTHONPATH=. uv run python src/main.py search "F1" --local
```

### Parse Local File
Parse a local M3U file and check its streams:
```bash
PYTHONPATH=. uv run python src/main.py parse yourfile.m3u --check
```

### Web Dashboard (New!)
Start the backend API and the frontend UI:
1. **Backend**: `PYTHONPATH=. uv run python src/api/web.py` (Runs on http://localhost:8000)
2. **Frontend**: `cd web && npm run dev` (Runs on http://localhost:5173)

### Source Tracking
All channels are now tagged with their source for better traceability:
- **github**: Channels from GitHub repositories (including iptv-org)
- **iptv-org**: Channels from the official iptv-org API
- **web-search**: Channels discovered via web search

The Web UI includes a source filter to narrow down results by origin.

---

## 📦 Deployment

### Docker Deploy (Recommended)

```bash
# Clone repository
git clone https://github.com/your-username/iptv-tools.git
cd iptv-tools

# Quick deploy (development)
./deploy.sh

# Deploy with frontend
./deploy.sh --with-frontend

# Production deploy (requires sudo)
sudo ./deploy-prod.sh

# Verify installation
docker-compose exec api python src/main.py search "CCTV"
```

For detailed deployment guide, see [DEPLOYMENT.md](DEPLOYMENT.md).

---

## 📅 Roadmap: Phase 5 (Future)
- [ ] **Live Scraper Integration**: Trigger full scraping from the Web UI.
- [ ] **Multi-user Support**: Add user authentication and channel management.
