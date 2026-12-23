import uuid
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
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

        # Phase 1: Mark as running (separate transaction, commit immediately)
        async with async_session_factory() as db:
            analysis = await db.get(Analysis, analysis_id)
            if not analysis or analysis.status != AnalysisStatus.QUEUED:
                return
            analysis.status = AnalysisStatus.RUNNING
            analysis.started_at = datetime.now(timezone.utc)

            result = await db.execute(
                select(AgentRun).where(AgentRun.analysis_id == analysis_id)
            )
            agent_run_ids = [ar.id for ar in result.scalars().all()]
            await db.commit()

        # Phase 2: Run agents sequentially (each in its own session)
        results = []
        total_agents = len(agent_run_ids)
        for i, agent_run_id in enumerate(agent_run_ids):
            async with async_session_factory() as session:
                orch = AgentOrchestrator(session)
                try:
                    await orch._run_agent(agent_run_id)
                    results.append(None)
                except Exception as e:
                    results.append(e)
                # Commit agent's work — flush() in _run_agent is not enough;
                # session close on async-with exit rolls back otherwise.
                await session.commit()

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
                        # AgentRun doesn't exist yet — set it
                        ar = AgentRun(id=agent_run_id, analysis_id=analysis.id, role="unknown", status="failed", error_message=str(results[i]))
                        db.add(ar)

            analysis.status = AnalysisStatus.COMPLETED
            analysis.overall_progress = 1.0
            analysis.completed_at = datetime.now(timezone.utc)

            # Build summary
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
                    1 for i, ar_id in enumerate(agent_run_ids)
                    if i < len(results) and results[i] is None
                ),
                "agents_total": len(agent_run_ids),
            }
            await db.commit()

    async def _run_agent(self, agent_run_id: uuid.UUID):
        """Execute a single agent with AI provider."""
        # Retry helper for SQLite locking
        async def _flush_with_retry(session, max_retries=5):
            for attempt in range(max_retries):
                try:
                    await session.flush()
                    return
                except Exception as e:
                    if "database is locked" in str(e) and attempt < max_retries - 1:
                        await asyncio.sleep(0.5 * (attempt + 1))
                        continue
                    raise

        agent_run = await self.db.get(AgentRun, agent_run_id)
        if not agent_run:
            return

        try:
            agent_run.status = "running"
            agent_run.started_at = datetime.now(timezone.utc)
            await _flush_with_retry(self.db)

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

            # Read file content for top files (re-fetch tarball if ephemeral /tmp is cold)
            import os
            from pathlib import Path
            from app.services.git_service import fetch_repo_to_dir
            from app.config import settings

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

            # Run the agent
            result = await agent.analyze(context)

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
            await _flush_with_retry(self.db)

        except Exception as e:
            agent_run.status = "failed"
            agent_run.error_message = str(e)
            agent_run.completed_at = datetime.now(timezone.utc)
            try:
                await self.db.flush()
            except Exception:
                pass
