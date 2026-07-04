# ☀️ Helios — AI Engineering Team

**Transform any GitHub repository into a fully analyzed engineering project.**

Helios deploys multiple specialized AI engineers that work in parallel to analyze architecture, review code, check security, detect performance issues, and generate comprehensive engineering reports.

> Built for hackathons, portfolio demos, and open-source contributions.

---

## ✨ Features

| Feature | Description |
|---|---|
| **Repository Import** | Paste any public GitHub URL |
| **Language Detection** | Auto-detect languages, frameworks, package managers |
| **AI Engineering Team** | 4 specialized agents analyze in parallel |
| **Architecture Analysis** | Module boundaries, coupling, cohesion, patterns |
| **Code Review** | Bugs, code smells, complexity, SOLID violations |
| **Security Review** | Vulnerabilities, secrets, injection risks |
| **Performance Review** | Bottlenecks, N+1 queries, algorithm efficiency |
| **Report Export** | Download findings as Markdown |

---

## 🏗️ Architecture

```
┌─────────────┐     ┌──────────────┐     ┌──────────────┐
│   Next.js   │────▶│   FastAPI    │────▶│  PostgreSQL  │
│   Frontend  │     │   Backend    │     │     + Redis  │
└─────────────┘     └──────┬───────┘     └──────────────┘
                           │
                    ┌──────▼───────┐
                    │  AI Provider │────▶ Groq API
                    │  Interface   │     (GPT-OSS-120B)
                    └──────┬───────┘
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
       Architecture   Code Review   Security   Performance
           Agent        Agent        Agent       Agent
```

### Key Design Decisions

1. **AI Provider Interface** — All AI communication goes through a provider abstraction. Swap models without touching agent code.
2. **Shallow Clone** — Repos cloned with `depth=1` for speed. Full history is unnecessary for static analysis.
3. **Async In-Process Agents** — Agents run as in-process async tasks (I/O-bound, waiting on API). No Celery needed.
4. **SSE on Deck** — Currently polling-based progress; SSE streaming ready when needed.
5. **Regex-based Import Parsing** — For MVP; Tree-sitter AST parsing ready for post-MVP.

---

## 🚀 Quick Start

### Prerequisites

- Python 3.12+
- Node.js 22+
- PostgreSQL 16+
- Redis 7+
- Groq API key

### Setup

```bash
# Clone the repository
git clone <repo-url> && cd project-helios

# Backend
cd backend
cp .env.example .env  # Add your GROQ_API_KEY
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload

# Frontend (new terminal)
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

Open http://localhost:3000

### Docker

```bash
docker compose up --build
```

---

## 🧪 API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/api/v1/repositories` | Submit repo URL for analysis |
| `GET` | `/api/v1/repositories` | List repositories |
| `GET` | `/api/v1/repositories/{id}` | Get repo details |
| `DELETE` | `/api/v1/repositories/{id}` | Delete repo |
| `POST` | `/api/v1/analyses` | Trigger full analysis |
| `GET` | `/api/v1/analyses/{id}` | Get analysis status/results |
| `GET` | `/api/v1/analyses/{id}/agents` | Agent run statuses |
| `GET` | `/api/v1/analyses/{id}/findings` | All findings |
| `GET` | `/api/v1/analyses/{id}/reports` | List report types |
| `GET` | `/api/v1/analyses/{id}/reports/{type}` | Get report by type |
| `GET` | `/api/v1/analyses/{id}/reports/{type}/export` | Export as Markdown |
| `GET` | `/api/v1/repositories/{id}/files` | File tree |
| `GET` | `/api/v1/repositories/{id}/files/{path}` | File detail |

---

## 🤖 AI Engineering Team

| Agent | Role |
|---|---|
| 🏗️ **Architecture Agent** | Evaluates module boundaries, coupling, patterns |
| 🔍 **Code Review Agent** | Finds bugs, code smells, complexity issues |
| 🛡️ **Security Agent** | Detects vulnerabilities, secrets, injections |
| ⚡ **Performance Agent** | Identifies bottlenecks, N+1 queries |

Each agent has a specialized system prompt and structured JSON output format.

---

## 🗺️ Roadmap

See [ROADMAP.md](./ROADMAP.md) for the complete development roadmap.

---

## 📄 License

MIT
