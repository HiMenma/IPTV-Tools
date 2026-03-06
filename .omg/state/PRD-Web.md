# Product Requirement Document (PRD): IPTV-Tools Web MVP

## 1. Overview
The goal of the Web MVP is to provide a user-friendly interface for managing the IPTV channel database, searching for streams, and initiating validation tasks. This phase transitions the tool from a CLI-only utility to a full-stack application.

## 2. Tech Stack
- **Backend**: FastAPI (Python 3.10+)
- **Frontend**: React 18+ (TypeScript), Tailwind CSS, Vite
- **Data Fetching**: TanStack Query (React Query)
- **Database**: SQLite (Existing `iptv.db`)

## 3. MVP Features

### 3.1 Dashboard (Statistics)
- **Description**: A high-level overview of the channel database.
- **Data Points**:
  - Total number of channels.
  - Number of valid/online channels.
  - Number of invalid/offline channels.
  - Last database update timestamp.
- **Requirement**: Visual cards or a simple grid layout showing these metrics prominently.

### 3.2 Search Interface
- **Description**: An interactive table to browse and filter channels.
- **Functionality**:
  - **Keyword Input**: Live search by channel name or group title.
  - **Results Table**: Display columns for `Name`, `Group`, `URL`, `Status`, and `Last Checked`.
  - **Pagination**: Support for large datasets (e.g., 50-100 items per page).
  - **Live Filtering**: Results should update as the user types (with debouncing).

### 3.3 Validation Integration
- **Description**: Trigger and monitor the validation of stream URLs from the UI.
- **Functionality**:
  - **Trigger Button**: A "Start Validation" button to initiate the checker for all or filtered channels.
  - **Progress Monitor**: A progress bar or status indicator showing `X/Y` channels checked.
  - **Status Updates**: Real-time or polled updates of the database status reflected in the search table.

### 3.4 Export Functionality
- **Description**: Generate and download M3U playlists based on search results.
- **Functionality**:
  - **Export Button**: Download currently filtered search results as an `.m3u` file.
  - **Bulk Export**: Option to export the entire "Online" database.

## 4. Acceptance Criteria (AC)

### AC 1: Dashboard Accuracy
- [ ] Dashboard correctly reflects the total, valid, and invalid counts from the SQLite database.
- [ ] Counts update automatically after a validation run finishes.

### AC 2: Search Performance & UX
- [ ] Searching through 1000+ channels completes in under 200ms (API response time).
- [ ] Table is responsive and readable on mobile and desktop.
- [ ] URL column is truncated or has a "Copy to Clipboard" shortcut.

### AC 3: Validation Execution
- [ ] Clicking "Start Validation" triggers the existing `validator/checker.py` logic in a background thread or task.
- [ ] The UI does not freeze during validation.
- [ ] Validation status (Online/Offline) is correctly persisted to the database and visible in the UI.

### AC 4: Export Reliability
- [ ] The exported `.m3u` file is valid and can be opened by standard players (VLC, TiviMate).
- [ ] Exported files include standard tags (`#EXTM3U`, `#EXTINF`, `group-title`).

## 5. Non-Functional Requirements
- **Responsive Design**: UI must be fully functional on desktop and tablet.
- **Error Handling**: Friendly error messages if the backend is unreachable or if the database is locked.
- **Style**: Clean, modern "Dark Mode" aesthetic using Tailwind CSS.
