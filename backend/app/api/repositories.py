import uuid
import asyncio
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_db
from app.schemas.repository import RepositoryCreate, RepositoryResponse, RepositoryListResponse
from app.services.git_service import GitService

router = APIRouter()


_REPO_TASKS = set()

@router.post("", response_model=RepositoryResponse, status_code=202)
async def create_repository(
    payload: RepositoryCreate,
    db: AsyncSession = Depends(get_db),
):
    """Register a GitHub repository for analysis."""
    from app.services.git_service import GitService as _GS
    from app.dependencies import async_session_factory as _asf
    service = GitService(db)
    repo = await service.create_repository(payload.url, payload.branch)
    repo_id = repo.id
    await db.commit()

    async def _clone():
        async with _asf() as sess:
            svc = _GS(sess)
            await svc.clone_and_index(repo_id)
        _REPO_TASKS.discard(task)
    task = asyncio.ensure_future(_clone())
    _REPO_TASKS.add(task)

    return RepositoryResponse.model_validate(repo)


@router.get("", response_model=RepositoryListResponse)
async def list_repositories(
    page: int = 1,
    per_page: int = 20,
    db: AsyncSession = Depends(get_db),
):
    """List all registered repositories."""
    service = GitService(db)
    items, total = await service.list_repositories(page, per_page)
    return RepositoryListResponse(
        items=[RepositoryResponse.model_validate(r) for r in items],
        total=total,
        page=page,
        per_page=per_page,
    )


@router.get("/{repo_id}", response_model=RepositoryResponse)
async def get_repository(
    repo_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get repository details."""
    service = GitService(db)
    repo = await service.get_repository(repo_id)
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")
    return RepositoryResponse.model_validate(repo)


@router.delete("/{repo_id}", status_code=204)
async def delete_repository(
    repo_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Delete a repository and its data."""
    service = GitService(db)
    await service.delete_repository(repo_id)
