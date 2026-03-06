# PRD: Phase 1 - Foundation (CLI Scraper & Parser)

## 1. Project Overview
The goal of Phase 1 is to establish the core functionality for discovering and parsing IPTV sources via a command-line interface. This phase focuses on the "Search" and "Parse" components of the IPTV-Tools ecosystem.

## 2. MVP Features
### 2.1 GitHub Scraper
- **Keyword Search**: Search GitHub for `.m3u` and `.m3u8` files using channel-related keywords.
- **Repository Discovery**: Identify repositories frequently updated with IPTV playlists.
- **Raw Content Extraction**: Fetch the raw content of discovered M3U files for parsing.

### 2.2 M3U/M3U8 Parser
- **Standard Support**: Parse `#EXTM3U` header and `#EXTINF` metadata.
- **Data Extraction**: Extract channel name, group-title (category), and the stream URL.
- **Normalization**: Clean up channel names (remove extra whitespace, normalize casing).

### 2.3 CLI Interface
- **`search` Command**: Allow users to trigger a search by keyword (e.g., `iptv-search search "sports"`).
- **`parse` Command**: Allow users to parse a local or remote M3U file and display a summary.
- **Output Formatting**: Display results in a readable table format in the terminal.

### 2.4 Export Functionality
- **M3U Export**: Save search results into a new, consolidated `.m3u` file.
- **JSON Export**: Save structured data into a `.json` file for further processing.

## 3. Acceptance Criteria
| ID | Requirement | Acceptance Criteria |
|----|-------------|---------------------|
| AC1 | CLI Keyword Search | The CLI must accept a search term and return a list of matching channels found on GitHub. |
| AC2 | Robust Parsing | The parser must correctly handle files with and without `#EXTGRP` tags, extracting the URL as the primary identifier. |
| AC3 | File Output | Users must be able to specify an output file (e.g., `--output results.m3u`) and receive a valid M3U file. |
| AC4 | Error Handling | The CLI must gracefully handle GitHub API rate limits (displaying a clear message) and network timeouts. |
| AC5 | Feedback | The CLI must show a progress bar or status updates during the scraping process. |

## 4. Constraints & Technical Limits
- **GitHub API Limits**: Unauthenticated requests are limited to 60 per hour; authenticated requests to 5,000 per hour. Phase 1 will support optional PAT (Personal Access Token) configuration.
- **M3U Variability**: M3U files often contain non-standard tags or broken formatting. The parser must be "forgiving" and ignore malformed lines rather than crashing.
- **No Validation (Yet)**: Phase 1 will NOT include stream availability checking (this is reserved for Phase 2). It will only focus on discovery and parsing.

## 5. Success Metrics
- Successfully scrape at least 50 unique stream URLs for a common keyword (e.g., "news") within 30 seconds.
- 100% success rate in parsing standard-compliant M3U files.
