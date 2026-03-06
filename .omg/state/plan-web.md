# Web Development Plan: IPTV-Tools Web UI

## omg-planner: Decomposition & Roadmap

### 1. Web MVP Scope
The Web MVP aims to provide a user-friendly interface for managing, searching, and validating IPTV streams discovered by the CLI tool.

- **Dashboard**: High-level statistics of the database (total channels, online/offline counts, last update timestamps).
- **Interactive Search**: Real-time filtering and searching of the channel database with support for categories (group-title) and stream quality/status.
- **Validation Management**: A UI-driven way to trigger background validation tasks and monitor their progress.
- **Playlist Export**: Select channels from search results to create custom M3U/JSON playlists for download.
- **Stream Preview**: Basic integrated player (HLS.js/Video.js) to manually verify stream content.

### 2. Development Roadmap
- **Phase 3.1: Backend API Development (FastAPI)**
    - Implement RESTful endpoints to expose the SQLite database.
    - Integrate existing `Exporter` and `Validator` logic into background tasks.
    - Add basic search and pagination logic at the API level.
- **Phase 3.2: Frontend UI Development (React + Vite)**
    - Scaffold the frontend project with Vite and Tailwind CSS.
    - Build a responsive layout with a sidebar for navigation and a main content area for data tables/grids.
    - Implement data fetching and state management using TanStack Query.
- **Phase 3.3: Integration & Deployment**
    - Connect the React frontend to the FastAPI backend.
    - Add error boundaries and toast notifications for better UX.
    - (Optional) Dockerize the entire stack for easy deployment.

---

## omg-architect: Technical Design

### 1. API Structure (FastAPI)
The backend will be a RESTful API serving JSON data.

- `GET /api/v1/stats`: Returns database overview (total channels, source counts, status distribution).
- `GET /api/v1/channels`: List channels with query parameters for `q` (search), `group`, `status`, `limit`, and `offset`.
- `POST /api/v1/validate`: Triggers a background validation task for all channels or a filtered subset.
- `GET /api/v1/validate/status`: Returns the current progress (e.g., `checked_count`, `total_to_check`, `is_running`).
- `POST /api/v1/export`: Accepts a list of channel IDs and returns a signed URL or direct download for an M3U file.

### 2. Frontend Tech Stack
- **Framework**: React 18+ (Functional components, Hooks).
- **Build Tool**: Vite (Extremely fast HMR and optimized builds).
- **Styling**: Tailwind CSS (Utility-first, ensures consistent and responsive design).
- **Data Fetching**: Axios + TanStack Query (React Query) for robust caching and loading states.
- **Icons**: Lucide React.
- **Routing**: React Router 6.

### 3. Proposed Directory Structure
```text
IPTV-Tools/
├── src/
│   ├── api/                # FastAPI Backend
│   │   ├── main.py         # App initialization & middleware
│   │   ├── routes.py       # Endpoint definitions
│   │   ├── schemas.py      # Pydantic models for API
│   │   └── dependencies.py # DB sessions and auth (if needed)
│   ├── ... (existing core, scraper, storage)
├── web/                    # Frontend React App (Vite)
│   ├── src/
│   │   ├── components/     # UI components (Button, Table, Card)
│   │   ├── hooks/          # Custom hooks for API calls
│   │   ├── pages/          # Full page views (Dashboard, Search, Settings)
│   │   ├── store/          # Global state (if necessary)
│   │   └── App.tsx
│   ├── public/
│   ├── tailwind.config.js
│   ├── vite.config.ts
│   └── package.json
└── docker-compose.yml       # Orchestrate API and Web
```
