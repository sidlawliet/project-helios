# Architecture Decision Records

## ADR-001: AI Provider Interface

**Proposed by:** Software Architect  
**Status:** Accepted

**Decision:** All AI communication goes through a Provider Interface, never directly to Groq SDK.

**Rationale:** Allows swapping AI models without changing agent logic. Enables testing with mock providers. Follows Dependency Inversion Principle. The PRD explicitly mandates this.

**Alternatives considered:**
- Direct SDK usage throughout agents
- Shared prompt template library without provider abstraction

**Trade-offs:** Slight indirection overhead on each AI call.

---

## ADR-002: Async In-Process Agents

**Proposed by:** Backend Architect  
**Status:** Accepted

**Decision:** Agents run as in-process async tasks within the FastAPI worker, not as separate microservices or Celery tasks.

**Rationale:** All agents are I/O-bound (waiting on AI API). In-process asyncio avoids serialization overhead, simplifies error handling, and meets the 2-minute target. No Celery infrastructure required.

**Alternatives considered:**
- Celery task per agent
- Microservice per agent

**Trade-offs:** Less fault isolation. Single Python process limits parallelism to asyncio concurrency.

---

## ADR-003: Shallow Clone (depth=1)

**Proposed by:** Reality Checker  
**Status:** Accepted

**Decision:** Repositories cloned with `--depth=1`, stored in temp directory, cleaned up after indexing.

**Rationale:** Full history unnecessary for static analysis. Shallow clone is 10-100× faster. 500MB limit makes local storage feasible.

**Trade-offs:** Cannot analyze git history. Must re-clone on re-analysis if SHA changed.

---

## ADR-004: Regex-Based Import Parsing (MVP)

**Proposed by:** Reality Checker  
**Status:** Accepted

**Decision:** Use regex patterns for import/dependency extraction instead of Tree-sitter AST parsing.

**Rationale:** Covers 80% of use cases with zero native dependencies. Tree-sitter adds build complexity (native compilation) for marginal MVP benefit.

**Trade-offs:** Less accurate parsing for complex imports. Tree-sitter upgrade path ready for post-MVP.

---

## ADR-005: 4 Primary Agents

**Proposed by:** Senior Project Manager  
**Status:** Accepted

**Decision:** Ship with 4 agents (Architecture, Code Review, Security, Performance) rather than the full 11 from the PRD.

**Rationale:** Each agent is a distinct analysis dimension. 4 provides comprehensive coverage while 11 would add marginal demo value with linear prompt maintenance cost.

**Trade-offs:** Missing: Documentation generator, PR generator, Trend Researcher, Technical Writer. These are prompt additions, not architecture changes.

---

## ADR-006: Polling-Based Progress (MVP)

**Proposed by:** Reality Checker  
**Status:** Accepted

**Decision:** Frontend polls `GET /api/v1/analyses/{id}` every 2 seconds instead of SSE streaming.

**Rationale:** Simpler implementation. No Redis pub/sub dependency. SSE can be added later without changing the API contract (SSE endpoint is additional, not replacement).

**Trade-offs:** Higher latency on status updates (~2s). More server load from polling.

---

## ADR-007: PostgreSQL + Redis

**Proposed by:** Software Architect  
**Status:** Accepted

**Decision:** Use PostgreSQL (data persistence) + Redis (caching, pub/sub) per the PRD tech stack.

**Rationale:** PostgreSQL JSONB for flexible report schemas. Redis for future SSE pub/sub and request caching. This is the only "heavy" dependency kept after Reality Checker review — it's explicitly in the PRD.

**Trade-offs:** Requires running both services for development.
