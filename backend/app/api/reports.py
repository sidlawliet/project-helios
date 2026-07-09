import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_db
from app.services.report_service import ReportService

router = APIRouter()


@router.get("")
async def list_reports(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """List available report types for an analysis."""
    return {
        "reports": [
            {"type": "architecture", "label": "Architecture Report"},
            {"type": "code_review", "label": "Code Review Report"},
            {"type": "security", "label": "Security Report"},
            {"type": "performance", "label": "Performance Report"},
        ]
    }


@router.get("/{report_type}")
async def get_report(
    analysis_id: uuid.UUID,
    report_type: str,
    db: AsyncSession = Depends(get_db),
):
    """Get a specific report by type."""
    allowed = {"architecture", "code_review", "security", "performance"}
    if report_type not in allowed:
        raise HTTPException(status_code=400, detail=f"Invalid report type. Allowed: {allowed}")

    service = ReportService(db)
    report = await service.generate_report(analysis_id, report_type)
    return report


@router.get("/{report_type}/export")
async def export_report(
    analysis_id: uuid.UUID,
    report_type: str,
    db: AsyncSession = Depends(get_db),
):
    """Export a report as Markdown."""
    service = ReportService(db)
    if report_type == "full":
        markdown = await service.export_markdown(analysis_id)
    else:
        report = await service.generate_report(analysis_id, report_type)
        lines = [
            f"# Helios Report: {report_type.replace('_', ' ').title()}",
            f"",
            f"**Total Findings:** {report.get('total_findings', 0)}",
            f"",
            f"---",
            f"",
        ]
        for f in report.get("findings", []):
            lines.append(f"## {f['title']}")
            lines.append(f"- **Severity:** {f['severity']}")
            lines.append(f"- **Category:** {f['category']}")
            lines.append(f"- **File:** {f['file_path'] or 'N/A'}")
            if f.get("description"):
                lines.append(f"")
                lines.append(f"{f['description']}")
            if f.get("suggestion"):
                lines.append(f"> **Suggestion:** {f['suggestion']}")
            lines.append(f"")
        markdown = "\n".join(lines)

    from fastapi.responses import PlainTextResponse
    return PlainTextResponse(
        content=markdown,
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="helios-{report_type}-report.md"'},
    )
