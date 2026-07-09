from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.analysis import Analysis, AgentRun, Finding


class ReportService:
    """Generates and aggregates analysis reports."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def generate_report(self, analysis_id, report_type: str) -> dict:
        """Generate a structured report for a given analysis."""
        result = await self.db.execute(
            select(Analysis).where(Analysis.id == analysis_id)
        )
        analysis = result.scalar_one_or_none()
        if not analysis:
            return {"error": "Analysis not found"}

        agent_result = await self.db.execute(
            select(AgentRun.id).where(AgentRun.analysis_id == analysis_id)
        )
        agent_ids = agent_result.scalars().all()
        if not agent_ids:
            all_findings = []
        else:
            fres = await self.db.execute(
                select(Finding).where(Finding.agent_run_id.in_(agent_ids))
            )
            all_findings = list(fres.scalars().all())

        # Filter by report type
        type_filters = {
            "architecture": ["architecture", "coupling", "cohesion", "scalability"],
            "code_review": ["bug", "code_smell", "duplication", "complexity", "maintainability", "style"],
            "security": ["secrets", "injection", "xss", "auth", "unsafe_api", "input_validation", "configuration"],
            "performance": ["loop_efficiency", "memory", "rendering", "algorithm", "caching", "bundle", "async", "database"],
        }

        allowed = type_filters.get(report_type)
        filtered = all_findings if allowed is None else [f for f in all_findings if f.category in allowed]

        return {
            "analysis_id": str(analysis_id),
            "report_type": report_type,
            "status": analysis.status.value if hasattr(analysis.status, 'value') else analysis.status,
            "total_findings": len(filtered),
            "findings": [
                {
                    "id": str(f.id),
                    "file_path": f.file_path,
                    "category": f.category,
                    "severity": f.severity,
                    "title": f.title,
                    "description": f.description,
                    "code_snippet": f.code_snippet,
                    "line_start": f.line_start,
                    "line_end": f.line_end,
                    "effort_hours": f.effort_hours,
                    "suggestion": f.suggestion,
                }
                for f in filtered
            ],
        }

    async def export_markdown(self, analysis_id) -> str:
        """Export full report as Markdown."""
        result = await self.db.execute(
            select(Analysis).where(Analysis.id == analysis_id)
        )
        analysis = result.scalar_one_or_none()
        if not analysis:
            return "# Report Error\n\nAnalysis not found."

        from app.models.repository import Repository
        repo = await self.db.get(Repository, analysis.repository_id)

        lines = [
            f"# Helios Engineering Report",
            f"",
            f"**Repository:** {repo.name if repo else 'Unknown'}",
            f"**URL:** {repo.url if repo else 'N/A'}",
            f"**Status:** {analysis.status.value if hasattr(analysis.status, 'value') else analysis.status}",
            f"**Generated:** UTC",
            f"",
            f"---",
            f"",
        ]

        agent_result = await self.db.execute(
            select(AgentRun).where(AgentRun.analysis_id == analysis_id)
        )
        agents = agent_result.scalars().all()

        for agent in agents:
            lines.append(f"## {agent.role.replace('_', ' ').title()}")
            lines.append(f"")
            lines.append(f"- **Status:** {agent.status}")
            lines.append(f"- **Findings:** {agent.findings_count}")
            lines.append(f"")

            fres = await self.db.execute(
                select(Finding).where(Finding.agent_run_id == agent.id)
            )
            findings = fres.scalars().all()
            for f in findings:
                lines.append(f"### {f.title}")
                lines.append(f"")
                lines.append(f"- **Severity:** {f.severity}")
                lines.append(f"- **Category:** {f.category}")
                lines.append(f"- **File:** {f.file_path or 'N/A'}")
                if f.description:
                    lines.append(f"")
                    lines.append(f"{f.description}")
                if f.suggestion:
                    lines.append(f"")
                    lines.append(f"> **Suggestion:** {f.suggestion}")
                lines.append(f"")

        return "\n".join(lines)
