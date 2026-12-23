import asyncio
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.config import settings
from app.models.analysis import Analysis, AnalysisStatus, AgentRun, Finding
from app.models.repository import Repository
from app.models.file import FileNode


class AgentOrchestrator:
    """Manages multi-agent analysis lifecycle."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_analysis(self, repository_id: uuid.UUID) -> Analysis:
        analysis = Analysis(
            repository_id=repository_id,
            status=AnalysisStatus.QUEUED,
        )
        self.db.add(analysis)
        await self.db.flush()
        await self.db.refresh(analysis)

        # Create agent runs for the 4 primary agents
        for role in ["architecture", "code_review", "security", "performance"]:
            agent_run = AgentRun(
                analysis_id=analysis.id,
                role=role,
                status="pending",
            )
            self.db.add(agent_run)
        await self.db.flush()

        return analysis

    async def run_analysis(self, analysis_id: uuid.UUID):
        """Execute all agents concurrently and aggregate results."""
        from app.dependencies import async_session_factory
        from app.services.git_service import fetch_repo_to_dir

        # Phase 1: Mark as running (separate transaction, commit immediately)
        async with async_session_factory() as db:
            analysis = await db.get(Analysis, analysis_id)
            if not analysis or analysis.status != AnalysisStatus.QUEUED:
                return
            analysis.status = AnalysisStatus.RUNNING
            analysis.overall_progress = 0.05
            analysis.started_at = datetime.now(timezone.utc)

            repo = await db.get(Repository, analysis.repository_id)
            result = await db.execute(
                select(AgentRun).where(AgentRun.analysis_id == analysis_id)
            )
            agent_run_ids = [ar.id for ar in result.scalars().all()]
            await db.commit()

        # Pre-warm local repo directory once before launching concurrent agents
        if repo:
            local_path = repo.local_path or str(Path(settings.REPO_STORAGE_PATH) / str(repo.id))
            if not os.path.isdir(local_path):
                try:
                    await fetch_repo_to_dir(repo.url, repo.branch or "main", Path(local_path))
                except Exception:
                    pass

        async def _run_one(agent_run_id: uuid.UUID):
            async with async_session_factory() as session:
                orch = AgentOrchestrator(session)
                try:
                    await orch._run_agent(agent_run_id)
                    await session.commit()
                    return None
                except Exception as e:
                    await session.rollback()
                    return e

        # Phase 2: Run agents concurrently on Postgres, or sequentially on SQLite to avoid write locks
        if settings.DATABASE_URL.startswith("sqlite"):
            results = []
            for ar_id in agent_run_ids:
                results.append(await _run_one(ar_id))
        else:
            results = await asyncio.gather(
                *[_run_one(ar_id) for ar_id in agent_run_ids],
                return_exceptions=True,
            )

        # Phase 3: Mark as completed (separate transaction)
        async with async_session_factory() as db:
            analysis = await db.get(Analysis, analysis_id)
            # Record per-agent failures
            for i, agent_run_id in enumerate(agent_run_ids):
                if i < len(results) and isinstance(results[i], Exception):
                    found = await db.get(AgentRun, agent_run_id)
                    if found:
                        found.status = "failed"
                        found.error_message = str(results[i])
                    else:
                        ar = AgentRun(
                            id=agent_run_id,
                            analysis_id=analysis.id,
                            role="unknown",
                            status="failed",
                            error_message=str(results[i]),
                        )
                        db.add(ar)

            analysis.status = AnalysisStatus.COMPLETED
            analysis.overall_progress = 1.0
            analysis.completed_at = datetime.now(timezone.utc)

            if agent_run_ids:
                fres = await db.execute(
                    select(Finding).where(Finding.agent_run_id.in_(agent_run_ids))
                )
                all_findings = list(fres.scalars().all())
            else:
                all_findings = []

            analysis.result_summary = {
                "total_findings": len(all_findings),
                "agents_completed": sum(
                    1 for i, _ in enumerate(agent_run_ids)
                    if i < len(results) and results[i] is None
                ),
                "agents_total": len(agent_run_ids),
            }
            await db.commit()

    async def _commit_progress(self, agent_run: AgentRun, pct: int, status: str | None = None):
        """Persist intermediate agent progress so polling clients see gradual updates."""
        if status is not None:
            agent_run.status = status
        agent_run.progress_pct = max(agent_run.progress_pct or 0, pct)
        for attempt in range(5):
            try:
                await self.db.commit()
                return
            except Exception as e:
                if "database is locked" in str(e) and attempt < 4:
                    await asyncio.sleep(0.3 * (attempt + 1))
                    continue
                raise

    async def _progress_heartbeat(self, agent_run_id: uuid.UUID, stop_event: asyncio.Event):
        """Increment progress smoothly on Postgres while waiting for the LLM call."""
        from app.dependencies import async_session_factory

        for target_pct in (48, 60, 72, 82, 88):
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=1.6)
                return
            except asyncio.TimeoutError:
                pass
            try:
                async with async_session_factory() as hb_db:
                    ar = await hb_db.get(AgentRun, agent_run_id)
                    if not ar or ar.status != "running" or (ar.progress_pct or 0) >= target_pct:
                        continue
                    ar.progress_pct = target_pct
                    await hb_db.commit()
            except Exception:
                pass

    async def _run_agent(self, agent_run_id: uuid.UUID):
        """Execute a single agent with AI provider."""
        agent_run = await self.db.get(AgentRun, agent_run_id)
        if not agent_run:
            return

        try:
            agent_run.started_at = datetime.now(timezone.utc)
            await self._commit_progress(agent_run, 15, status="running")

            from app.providers.base import get_provider
            from app.agents.base import create_agent

            provider = get_provider()
            agent = create_agent(agent_run.role, provider)

            # Load repository context
            analysis = await self.db.get(Analysis, agent_run.analysis_id)
            repo = await self.db.get(Repository, analysis.repository_id)

            # Get file listing with content (top 30 key files)
            file_result = await self.db.execute(
                select(FileNode)
                .where(FileNode.repository_id == repo.id)
                .order_by(FileNode.loc.desc())
                .limit(60)
            )
            files = file_result.scalars().all()

            from app.services.git_service import fetch_repo_to_dir

            local_path = repo.local_path or str(Path(settings.REPO_STORAGE_PATH) / str(repo.id))
            if not os.path.isdir(local_path):
                try:
                    await fetch_repo_to_dir(repo.url, repo.branch or "main", Path(local_path))
                    repo.local_path = local_path
                except Exception:
                    pass

            file_list = []
            for f in files[:30]:
                content = ""
                if local_path:
                    try:
                        fpath = os.path.join(local_path, f.path)
                        with open(fpath, "r", encoding="utf-8", errors="replace") as fh:
                            lines = fh.readlines()
                            content = "".join(lines[:200])
                    except (OSError, IOError):
                        content = ""
                file_list.append({
                    "path": f.path,
                    "language": f.language,
                    "loc": f.loc,
                    "content": content,
                })

            context = {
                "repo_name": repo.name,
                "repo_url": repo.url,
                "language_stats": repo.language_stats,
                "file_count": repo.file_count,
                "files": file_list,
            }

            await self._commit_progress(agent_run, 35)

            # Run the agent with gradual heartbeat updates while waiting on LLM
            stop_event = asyncio.Event()
            hb_task = None
            if not settings.DATABASE_URL.startswith("sqlite"):
                hb_task = asyncio.create_task(self._progress_heartbeat(agent_run_id, stop_event))

            try:
                result = await agent.analyze(context)
            finally:
                stop_event.set()
                if hb_task is not None:
                    await hb_task

            await self._commit_progress(agent_run, 92)

            # Store findings
            for finding_data in result.get("findings", []):
                finding = Finding(
                    agent_run_id=agent_run.id,
                    file_path=finding_data.get("file_path"),
                    category=finding_data.get("category", "general"),
                    severity=finding_data.get("severity", "info"),
                    title=finding_data.get("title", "Untitled finding"),
                    description=finding_data.get("description"),
                    code_snippet=finding_data.get("code_snippet"),
                    line_start=finding_data.get("line_start"),
                    line_end=finding_data.get("line_end"),
                    effort_hours=finding_data.get("effort_hours"),
                    suggestion=finding_data.get("suggestion"),
                )
                self.db.add(finding)

            agent_run.status = "completed"
            agent_run.progress_pct = 100
            agent_run.findings_count = len(result.get("findings", []))
            agent_run.completed_at = datetime.now(timezone.utc)
            await self.db.flush()

        except Exception as e:
            agent_run.status = "failed"
            agent_run.error_message = str(e)
            agent_run.completed_at = datetime.now(timezone.utc)
            try:
                await self.db.flush()
            except Exception:
                pass
