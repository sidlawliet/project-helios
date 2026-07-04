# Architecture

## System Overview

Helios uses a 4-layer architecture:

1. **Presentation** — Next.js SPA with streaming-ready UI
2. **API** — FastAPI REST endpoints
3. **Worker** — Async agent execution
4. **Data** — PostgreSQL + Redis

```
┌─────────────────────────────────────────────────────┐
│                  Next.js Frontend                    │
│  ┌─────────┐ ┌──────────┐ ┌────────┐ ┌──────────┐  │
│  │ Landing │ │ Dashboard│ │ Agents │ │ Reports  │  │
│  │   Page  │ │  Tabs    │ │ Cards  │ │  Panel   │  │
│  └─────────┘ └──────────┘ └────────┘ └──────────┘  │
└────────────────────┬────────────────────────────────┘
                     │ HTTP + SSE
┌────────────────────▼────────────────────────────────┐
│                  FastAPI Backend                     │
│  ┌─────────┐ ┌──────────┐ ┌────────┐ ┌──────────┐  │
│  │ Routes  │ │ Services │ │ Agents │ │ Providers│  │
│  └─────────┘ └──────────┘ └────────┘ └──────────┘  │
└────────────────────┬────────────────────────────────┘
                     │
┌────────────────────┼────────────────────────────────┐
│         ┌──────────▼──────────┐                     │
│         │  AI Provider Layer  │                     │
│         │  (Provider Interface)                     │
│         └──────────┬──────────┘                     │
│                    │ HTTP/JSON                       │
│         ┌──────────▼──────────┐                     │
│         │ Groq API           │                     │
│         │ (GPT-OSS-120B)     │                     │
│         └─────────────────────┘                     │
│                                                     │
│  ┌─────────────┐  ┌─────────────┐                   │
│  │ PostgreSQL  │  │    Redis    │                   │
│  │   (Data)    │  │  (Cache)    │                   │
│  └─────────────┘  └─────────────┘                   │
└─────────────────────────────────────────────────────┘
```

## Module Boundaries

### Frontend (`frontend/`)
- `src/app/` — Next.js App Router pages
- `src/components/` — React components (dashboard, cards, badges)
- `src/lib/` — API client
- `src/types/` — TypeScript interfaces

### Backend (`backend/app/`)
- `api/` — Route handlers (thin, delegate to services)
- `services/` — Business logic (HTTP-agnostic)
- `agents/` — AI agent classes (BaseAgent + specializations)
- `providers/` — AI provider interface + implementations
- `models/` — SQLAlchemy ORM models
- `schemas/` — Pydantic request/response models
- `core/` — Config, errors, logging
- `tasks/` — Async background task definitions

## Data Flow

1. **User submits URL** → `POST /api/v1/repositories`
2. **Backend clones repo** (GitPython, depth=1) → `repositories` table
3. **Indexer walks files** → Language detection → Import parsing → `file_nodes` table
4. **User triggers analysis** → `POST /api/v1/analyses`
5. **Orchestrator spawns 4 agents** concurrently via asyncio
6. **Each agent calls AI** via provider layer with structured prompt
7. **Findings stored** → `findings` table
8. **Dashboard polls** → displays progress & results
9. **Reports generated** → from aggregated findings

## AI Provider Layer

All AI communication flows through the provider interface:

```
BaseAgent → AIProvider.chat() → OpenAI-compatible API → Structured JSON → Database
```

The `AIProvider` abstract class in `providers/base.py` defines the contract.
`GroqProvider` in `providers/groq.py` implements it.

Adding a new provider (Claude, Gemini, etc.) requires only implementing the `AIProvider` interface.

## Database Schema

7 tables:
- `repositories` — indexed repos
- `analyses` — analysis sessions
- `file_nodes` — indexed files
- `analysis_module_results` — per-module results
- `agent_runs` — per-agent execution state
- `findings` — AI-generated findings

## Decision Records

See [AGENT_DECISIONS.md](./AGENT_DECISIONS.md) for all Architecture Decision Records.
