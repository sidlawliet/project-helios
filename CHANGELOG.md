# Changelog

## [0.3.0] — 2026-07-08

### Changed
- **Switched AI provider**: OpenCode Zen → Groq API (`openai/gpt-oss-120b` model)
- **New provider file**: `backend/app/providers/groq.py`
- **Removed**: `backend/app/providers/opencode_zen.py`
- **Updated**: config, .env files, provider registry, and all docs

## [0.2.0] — 2026-07-04

### Phase A — Critical Demo Blockers (Completed)

#### Backend Fixes
- **Fixed**: Analysis race condition — frontend now polls repo status=READY before triggering agent analysis
- **Fixed**: Shared AsyncSession across parallel agents — each agent now gets its own DB session
- **Fixed**: File contents now sent to AI agents (top 30 files, 200 lines each) — previously agents saw filenames only
- **Fixed**: JSON output parsing uses regex extraction with 2-attempt retry — no more silent data loss on parse failure
- **Fixed**: `asyncio.gather` now uses `return_exceptions=True` — one agent failure doesn't cancel others
- **Fixed**: All models registered with `Base.metadata` for Alembic autogeneration
- **Fixed**: Lifespan shutdown handler disposes DB engine and Redis connections
- **Fixed**: `_count_files` no longer uses detached session in background task
- **Fixed**: `updated_at` uses timezone-aware datetimes (no more asyncpg type errors)
- **Fixed**: Report type filtering now includes all architecture agent categories (coupling, cohesion, scalability)
- **Fixed**: N+1 query in report generation — replaced per-agent loop with single `in_()` query
- **Fixed**: URL validation — rejects `file://`, `git://`, SSH protocol and embedded credentials
- **Fixed**: `analysis_id` path param typed as `uuid.UUID` in report routes (was `str`)
- **Added**: Retry logic in AI provider (3 retries, exponential backoff on 429/502/503)
- **Added**: `close()` abstract method to AIProvider ABC for proper cleanup
- **Removed**: Dead code (ProgressService, CacheService, analysis_module_results table, task wrappers)
- **Removed**: Unused npm deps (recharts, reactflow removed from package.json)

#### Frontend Fixes
- **Added**: FindingsPanel component — renders real findings from API with severity summary, category tabs, file detail view
- **Added**: DependencyGraph component — interactive React Flow visualization of repository structure
- **Added**: Architecture tab in dashboard with graph + node detail panel
- **Fixed**: Dashboard polling now stops on terminal states (completed/failed)
- **Fixed**: Progress bar no longer shows fake 30% fallback
- **Fixed**: Landing page shows error messages for API failures
- **Fixed**: Landing page waits for repo clone before triggering analysis

### Phase B — PRD Features (Completed)

#### Framework Detection
- **Added**: `FRAMEWORK_PATTERNS` dict in indexer with 17 framework definitions
- **Added**: Auto-detection of frameworks from file presence, config files, and glob patterns
- **Stored**: Detected frameworks in `language_stats["_frameworks"]` JSONB field

#### Technical Debt
- **Added**: `GET /api/v1/analyses/{id}/tech-debt` endpoint with heatmap data, maintainability scores, severity summary
- **Added**: Color-coded severity reporting (green/yellow/red based on maintainability score)

#### Pull Request Generator
- **Added**: `PRGeneratorAgent` — generates structured PR suggestions from analysis findings
- **Added**: `GET /api/v1/analyses/{id}/pull-requests` endpoint
- **Registered**: PR generator in agent factory

### Tech
- 0 syntax errors across all 35+ Python backend files
- Frontend production build compiles cleanly (194 kB analysis page with reactflow)
- All specialist recommendations applied and verified
