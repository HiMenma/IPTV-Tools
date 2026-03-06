# Plan & Architecture: IPTV Search Tool

## omg-planner: Decomposition & Roadmap

### 1. Key Features
- **Multi-Source Scraping**: Support for GitHub Search API, search engines (Google/DuckDuckGo), and known public IPTV aggregators (iptv-org).
- **M3U/M3U8 Parsing**: Robust parsing of IPTV playlists to extract stream URLs, channel names, groups, and logos.
- **Async Stream Validation**: High-concurrency checking of stream availability, latency, status codes, and media information (resolution/bitrate).
- **Keyword-Based Search**: Local indexing of scraped channels for fast searching by keyword or category.
- **Flexible Export**: Generate cleaned and validated M3U, JSON, or TXT files based on search results.

### 2. Development Roadmap
- **Phase 1: Foundation (CLI Scraper & Parser)**
    - Implement basic GitHub and search engine scrapers.
    - Develop the M3U/M3U8 parser and data model.
    - Create a CLI for simple keyword searches across scraped data.
- **Phase 2: Reliability (Async Validator & Database)**
    - Implement an `aiohttp`-based validator for batch stream checking.
    - Add SQLite/TinyDB persistence to store and cache results.
    - Improve metadata extraction (resolution, codec).
- **Phase 3: Integration (API & Web UI)**
    - Build a FastAPI-based backend for searching the local database.
    - Develop a simple React/Vue frontend for easier playlist management and search.
    - Add automated periodic updates for sources.

---

## omg-architect: Technical Design

### 1. Tech Stack
- **Language**: Python 3.10+ (Excellent ecosystem for scraping and async I/O).
- **Async Framework**: `httpx` or `aiohttp` for non-blocking network requests (scraping and validation).
- **Scraping Tools**: `BeautifulSoup4` for static pages, `Playwright` (optional) for JS-heavy sites.
- **M3U Processing**: `m3u8` library for standard-compliant playlist parsing.
- **Database**: `SQLite` with `SQLAlchemy` or `Tortoise-ORM` for persistent storage and search.
- **CLI Framework**: `Typer` or `Click`.

### 2. System Architecture
```
[ External Sources ] 
      |
      v
[ Scraper Layer ] ----> [ Parser & Normalizer ]
(GitHub, Search, APIs)      (Standardize Names/Groups)
                                  |
                                  v
[ Validator Layer ] <--- [ Storage (SQLite/JSON) ]
(Async Status & Meta)             |
                                  v
                        [ Export & Search API ]
                        (M3U, JSON, Search Interface)
```

### 3. Proposed Search Sources/APIs
- **GitHub API**: Search for `path:*.m3u` or `path:*.m3u8` with keywords.
- **iptv-org API**: Leverage the massive community-maintained list at `iptv-org/iptv`.
- **Search Engines**: Use Dorking patterns like `intitle:"index of" m3u8` or `filetype:m3u iptv`.
- **Telegram/Pastebin**: Scrapers for common IPTV sharing platforms.

### 4. Project Structure
```text
IPTV-Tools/
├── src/
│   ├── scraper/         # GitHub, Google, iptv-org scrapers
│   │   ├── base.py      # Base scraper interface
│   │   └── github.py    # GitHub specific logic
│   ├── core/            # M3U parsing and data models
│   │   ├── parser.py
│   │   └── models.py
│   ├── validator/       # Async stream checking logic
│   │   └── checker.py
│   ├── storage/         # DB models and migrations
│   │   └── database.py
│   ├── api/             # Search and export logic
│   │   └── exporter.py
│   └── main.py          # CLI entry point
├── tests/               # Unit and integration tests
├── requirements.txt     # Dependency list
└── README.md
```
