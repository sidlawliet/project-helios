import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.dependencies import get_db
from app.models.file import FileNode

router = APIRouter()


@router.get("")
async def get_file_tree(
    repo_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get file tree for a repository."""
    result = await db.execute(
        select(FileNode).where(FileNode.repository_id == repo_id)
    )
    files = result.scalars().all()

    # Build tree structure
    root = {"name": "/", "type": "directory", "children": []}

    for f in files:
        parts = f.path.replace("\\", "/").split("/")
        current = root
        path_so_far = []
        for i, part in enumerate(parts):
            path_so_far.append(part)
            existing = next(
                (c for c in current.get("children", []) if c["name"] == part),
                None,
            )
            if existing is None:
                is_file = i == len(parts) - 1 and "." in part
                node = {
                    "name": part,
                    "type": "file" if is_file else "directory",
                    "children": [],
                }
                if is_file:
                    node["path"] = "/".join(path_so_far)
                    node["language"] = f.language
                    node["loc"] = f.loc
                current.setdefault("children", []).append(node)
                current = node
            else:
                current = existing
    return root


@router.get("/{full_path:path}")
async def get_file_detail(
    repo_id: uuid.UUID,
    full_path: str,
    db: AsyncSession = Depends(get_db),
):
    """Get file details and AI summary."""
    result = await db.execute(
        select(FileNode).where(
            FileNode.repository_id == repo_id,
            FileNode.path == full_path,
        )
    )
    file = result.scalar_one_or_none()
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    return {
        "path": file.path,
        "language": file.language,
        "loc": file.loc,
        "complexity": file.complexity,
        "maintainability": file.maintainability,
        "tech_debt_est": file.tech_debt_est,
        "ai_summary": file.ai_summary,
        "dependencies": file.dependencies or [],
    }
