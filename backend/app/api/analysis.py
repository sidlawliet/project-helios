import uuid
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from collections import defaultdict
from app.dependencies import get_db
from app.schemas.analysis import AnalysisResponse, AnalysisTrigger
from app.models.analysis import Analysis, AnalysisStatus, AgentRun, Finding
from app.models.repository import Repository
from app.models.file import FileNode
from app.services.agent_orchestrator import AgentOrchestrator

router = APIRouter()


@router.post("", response_model=AnalysisResponse, status_code=202)
async def trigger_analysis(
    payload: AnalysisTrigger,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """Trigger a full multi-agent analysis of a repository.
    Runs asynchronously in the background to prevent client timeouts."""
    orchestrator = AgentOrchestrator(db)
    analysis = await orchestrator.create_analysis(payload.repository_id)
    analysis_id = analysis.id
    await db.commit()

    # Run analysis asynchronously in the background
    from app.dependencies import async_session_factory as _asf
    async def _run():
        async with _asf() as sess:
            o = AgentOrchestrator(sess)
            await o.run_analysis(analysis_id)

    background_tasks.add_task(_run)

    # Re-fetch latest status
    await db.refresh(analysis)
    return AnalysisResponse.model_validate(analysis)


@router.get("/{analysis_id}", response_model=AnalysisResponse)
async def get_analysis(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get analysis status and results."""
    result = await db.execute(select(Analysis).where(Analysis.id == analysis_id))
    analysis = result.scalar_one_or_none()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    # Enrich with agent info
    agent_result = await db.execute(
        select(AgentRun).where(AgentRun.analysis_id == analysis_id)
    )
    agents = agent_result.scalars().all()

    # Calculate total findings & live overall progress from agent runs
    total_findings = 0
    agents_completed = 0
    progress_sum = 0
    for agent in agents:
        total_findings += agent.findings_count
        progress_sum += agent.progress_pct or 0
        if agent.status == "completed":
            agents_completed += 1

    resp = AnalysisResponse.model_validate(analysis)
    if analysis.status == AnalysisStatus.COMPLETED:
        resp.overall_progress = 1.0
    elif agents:
        live_progress = round(progress_sum / (len(agents) * 100.0), 4)
        resp.overall_progress = max(resp.overall_progress or 0.0, min(0.99, live_progress))
    resp.result_summary = resp.result_summary or {}
    resp.result_summary["total_findings"] = total_findings
    resp.result_summary["agents_completed"] = agents_completed
    resp.result_summary["agents_total"] = len(agents)

    return resp


@router.get("/{analysis_id}/findings")
async def get_findings(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get all findings for an analysis."""
    result = await db.execute(
        select(Finding).join(AgentRun).where(AgentRun.analysis_id == analysis_id)
    )
    findings = result.scalars().all()
    return {"findings": [
        {
            "id": str(f.id),
            "agent_run_id": str(f.agent_run_id),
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
        for f in findings
    ]}


@router.get("/{analysis_id}/findings/grouped")
async def get_findings_grouped(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get findings grouped by category/severity for easier frontend rendering."""
    result = await db.execute(
        select(Finding).join(AgentRun).where(AgentRun.analysis_id == analysis_id)
    )
    findings = result.scalars().all()

    # Group by category
    categories = {}
    severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}

    for f in findings:
        cat = f.category or "general"
        if cat not in categories:
            categories[cat] = []
        categories[cat].append({
            "id": str(f.id),
            "title": f.title,
            "severity": f.severity,
            "file_path": f.file_path,
            "description": f.description,
            "code_snippet": f.code_snippet,
            "suggestion": f.suggestion,
            "line_start": f.line_start,
            "line_end": f.line_end,
        })
        if f.severity in severity_counts:
            severity_counts[f.severity] += 1

    # Get agent role for context
    agent_result = await db.execute(
        select(AgentRun).where(AgentRun.analysis_id == analysis_id)
    )
    agents = agent_result.scalars().all()
    agent_roles = {str(a.id): a.role for a in agents}

    return {
        "total_findings": len(findings),
        "severity_counts": severity_counts,
        "categories": {k: {"findings": v, "count": len(v)} for k, v in categories.items()},
        "agents": {str(a.id): {"role": a.role, "status": a.status} for a in agents},
    }


@router.get("/{analysis_id}/agents")
async def get_agents(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get agent run statuses for an analysis."""
    result = await db.execute(
        select(AgentRun).where(AgentRun.analysis_id == analysis_id)
    )
    agents = result.scalars().all()
    return {"agents": [
        {
            "id": str(a.id),
            "role": a.role,
            "status": a.status,
            "progress_pct": a.progress_pct,
            "findings_count": a.findings_count,
            "error_message": a.error_message,
            "started_at": a.started_at.isoformat() if a.started_at else None,
            "completed_at": a.completed_at.isoformat() if a.completed_at else None,
        }
        for a in agents
    ]}


@router.get("/{analysis_id}/tech-debt")
async def get_tech_debt(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get technical debt analysis, heatmap data, and maintainability scores."""
    result = await db.execute(
        select(Analysis).where(Analysis.id == analysis_id)
    )
    analysis = result.scalar_one_or_none()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    # Get files with complexity/maintainability data
    file_result = await db.execute(
        select(FileNode).where(FileNode.repository_id == analysis.repository_id)
        .order_by(FileNode.complexity.desc().nullslast())
        .limit(100)
    )
    files = file_result.scalars().all()

    heatmap = []
    total_debt = 0.0
    file_count = 0
    for f in files:
        if f.complexity or f.maintainability or f.tech_debt_est:
            file_count += 1
            total_debt += f.tech_debt_est or 0
            # Color: green = healthy, yellow = needs work, red = critical
            score = f.maintainability if f.maintainability else (100 - (f.complexity or 0))
            color = "green"
            if score < 50:
                color = "red"
            elif score < 75:
                color = "yellow"

            heatmap.append({
                "path": f.path,
                "language": f.language,
                "complexity": f.complexity,
                "maintainability": f.maintainability,
                "tech_debt_est": f.tech_debt_est,
                "score": score,
                "color": color,
                "loc": f.loc,
            })

    return {
        "total_files_with_metrics": file_count,
        "total_estimated_debt_hours": round(total_debt, 1),
        "average_complexity": round(
            sum(f.complexity or 0 for f in files if f.complexity) / max(file_count, 1), 1
        ),
        "heatmap": heatmap,
        "severity_summary": {
            "healthy": sum(1 for h in heatmap if h["color"] == "green"),
            "needs_improvement": sum(1 for h in heatmap if h["color"] == "yellow"),
            "critical": sum(1 for h in heatmap if h["color"] == "red"),
        },
    }


@router.get("/{analysis_id}/dependency-graph")
async def get_dependency_graph(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get dependency graph data in React Flow format."""
    # Get the repository_id from the analysis
    result = await db.execute(
        select(Analysis).where(Analysis.id == analysis_id)
    )
    analysis = result.scalar_one_or_none()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    # Get files for this repo
    file_result = await db.execute(
        select(FileNode).where(FileNode.repository_id == analysis.repository_id)
        .order_by(FileNode.loc.desc()).limit(200)
    )
    files = file_result.scalars().all()

    nodes = []
    edges = []
    added_dirs = set()

    # Collect unique directories for cluster nodes
    for f in files:
        parts = f.path.split("/")
        for i in range(1, len(parts)):
            parent = "/".join(parts[:i])
            if parent not in added_dirs:
                added_dirs.add(parent)
                nodes.append({
                    "id": f"dir:{parent}",
                    "type": "default",
                    "position": {"x": 0, "y": 0},
                    "data": {"label": parts[i-1], "type": "directory", "path": parent},
                    "style": {
                        "background": "#1e1b4b",
                        "color": "#8faeff",
                        "border": "1px solid #312e81",
                        "borderRadius": "8px",
                        "padding": "6px 12px",
                        "fontSize": "12px",
                        "fontFamily": "JetBrains Mono, monospace",
                    },
                })

        # File nodes
        ext = f.extension or ""
        lang_colors = {
            ".py": "#3572A5", ".js": "#f7df1e", ".ts": "#3178c6",
            ".tsx": "#3178c6", ".jsx": "#61dafb", ".go": "#00ADD8",
            ".rs": "#dea584", ".java": "#b07219", ".rb": "#701516",
            ".vue": "#42b883", ".svelte": "#ff3e00", ".css": "#563d7c",
        }
        color = lang_colors.get(ext, "#6b7280")

        nodes.append({
            "id": f"file:{f.path}",
            "type": "default",
            "position": {"x": 0, "y": 0},
            "data": {
                "label": f.filename,
                "type": "file",
                "path": f.path,
                "language": f.language,
                "loc": f.loc,
            },
            "style": {
                "background": "#111827",
                "color": "#e5e7eb",
                "border": f"1px solid {color}40",
                "borderLeft": f"3px solid {color}",
                "borderRadius": "6px",
                "padding": "4px 10px",
                "fontSize": "11px",
                "fontFamily": "JetBrains Mono, monospace",
            },
        })

        # Edges: file -> parent directory
        parent_dir = "/".join(parts[:-1]) if len(parts) > 1 else ""
        if parent_dir:
            edges.append({
                "id": f"e:{parent_dir}->{f.path}",
                "source": f"dir:{parent_dir}",
                "target": f"file:{f.path}",
                "type": "smoothstep",
                "animated": False,
                "style": {"stroke": "#374151", "strokeWidth": 1},
            })

        # Edges: import relationships
        deps = f.dependencies or {}
        imports = deps.get("imports", [])
        for imp in imports[:5]:  # max 5 edges per file
            edge_id = f"imp:{f.path}->{imp}"
            edges.append({
                "id": edge_id,
                "source": f"file:{f.path}",
                "target": f"file:{imp}",
                "type": "smoothstep",
                "animated": True,
                "style": {"stroke": "#6366f1", "strokeWidth": 1, "opacity": 0.5},
            })

    return {"nodes": nodes, "edges": edges}


@router.get("/{analysis_id}/pull-requests")
async def get_pull_requests(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Generate pull request suggestions from analysis findings."""
    result = await db.execute(
        select(Analysis).where(Analysis.id == analysis_id)
    )
    analysis = result.scalar_one_or_none()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    if analysis.status != AnalysisStatus.COMPLETED:
        raise HTTPException(status_code=400, detail="Analysis must be completed first")

    from app.providers.base import get_provider
    from app.agents.base import create_agent

    # Get all findings
    findings_result = await db.execute(
        select(Finding).join(AgentRun).where(AgentRun.analysis_id == analysis_id)
    )
    findings = findings_result.scalars().all()

    repo = await db.get(Repository, analysis.repository_id)

    context = {
        "repo_name": repo.name if repo else "unknown",
        "findings": [
            {
                "title": f.title,
                "severity": f.severity,
                "file_path": f.file_path,
                "description": f.description,
                "category": f.category,
            }
            for f in findings
        ],
    }

    provider = get_provider()
    agent = create_agent("pr_generator", provider)
    result = await agent.analyze(context)
    return result
