import uuid
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from git import Repo
from app.config import settings
from app.models.repository import Repository, RepoStatus
from app.services.indexer import IndexerService


class GitService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_repository(self, url: str, branch: str = "main") -> Repository:
        repo = Repository(
            url=url,
            branch=branch,
            name=url.rstrip("/").split("/")[-1].replace(".git", ""),
            status=RepoStatus.PENDING,
        )
        self.db.add(repo)
        await self.db.flush()
        await self.db.refresh(repo)
        return repo

    async def clone_and_index(self, repo_id: uuid.UUID):
        from app.dependencies import async_session_factory

        async with async_session_factory() as session:
            repo = await session.get(Repository, repo_id)
            if not repo:
                return
            try:
                repo.status = RepoStatus.CLONING
                await session.flush()

                clone_path = Path(settings.REPO_STORAGE_PATH) / str(repo_id)
                if clone_path.exists():
                    shutil.rmtree(str(clone_path))
                clone_path.mkdir(parents=True, exist_ok=True)

                cloned = Repo.clone_from(repo.url, str(clone_path), depth=1)
                repo.local_path = str(clone_path)
                if cloned.head and cloned.head.is_valid():
                    repo.commit_sha = cloned.head.commit.hexsha
                if cloned.active_branch:
                    repo.default_branch = cloned.active_branch.name
                repo.status = RepoStatus.INDEXING
                await session.flush()

                indexer = IndexerService(session)
                await indexer.index_repository(repo_id, str(clone_path))

                repo.status = RepoStatus.READY
                repo.file_count = await self._count_files(repo_id, session)
                repo.last_indexed_at = datetime.now(timezone.utc)
                await session.commit()

            except Exception as e:
                repo.status = RepoStatus.ERROR
                repo.error_message = str(e)
                await session.commit()

    async def get_repository(self, repo_id: uuid.UUID) -> Repository | None:
        return await self.db.get(Repository, repo_id)

    async def list_repositories(self, page: int = 1, per_page: int = 20):
        query = (
            select(Repository)
            .order_by(Repository.created_at.desc())
            .offset((page - 1) * per_page)
            .limit(per_page)
        )
        result = await self.db.execute(query)
        items = result.scalars().all()

        count_query = select(func.count(Repository.id))
        total = (await self.db.execute(count_query)).scalar()

        return items, total

    async def delete_repository(self, repo_id: uuid.UUID):
        repo = await self.db.get(Repository, repo_id)
        if repo:
            if repo.local_path and Path(repo.local_path).exists():
                shutil.rmtree(repo.local_path, ignore_errors=True)
            await self.db.delete(repo)
            await self.db.flush()

    async def _count_files(self, repo_id: uuid.UUID, session: AsyncSession = None) -> int:
        from app.models.file import FileNode

        db = session or self.db
        result = await db.execute(
            select(func.count(FileNode.id)).where(FileNode.repository_id == repo_id)
        )
        return result.scalar() or 0
