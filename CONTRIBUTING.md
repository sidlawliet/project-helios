# Contributing

## Development Setup

1. Clone the repo
2. `cd backend && python -m venv .venv && pip install -r requirements.txt`
3. `cd frontend && npm install`
4. Copy `.env.example` to `.env` and add your `GROQ_API_KEY`
5. Run `docker compose up postgres redis -d` for infrastructure
6. Run `alembic upgrade head` to create database tables
7. Start backend: `uvicorn app.main:app --reload`
8. Start frontend: `npm run dev`

## Code Style

- **Python**: Type-annotated, async-first, Black formatting
- **TypeScript**: Strict mode, `"use client"` for interactive components
- **All AI communication** must go through the `AIProvider` interface
- **No secrets** in frontend code or committed files

## Pull Request Process

1. Ensure all Python files parse (`ast.parse`)
2. Ensure frontend builds (`npm run build`)
3. Update CHANGELOG.md for notable changes
4. Update AGENT_DECISIONS.md for architectural decisions
