import asyncio
import io
import os
import re
import shutil
import tarfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.config import settings
from app.models.repository import Repository, RepoStatus
from app.services.indexer import IndexerService

_GITHUB_RE = re.compile(r"^https?://(?:www\.)?github\.com/([^/]+)/([^/]+?)(?:\.git)?/?$")


async def fetch_repo_to_dir(url: str, branch: str, dest_dir: Path) -> tuple[str | None, str | None]:
    """Populate dest_dir with repo contents via GitHub tarball (no git binary required) or git clone."""
    if dest_dir.exists():
        shutil.rmtree(str(dest_dir), ignore_errors=True)
    dest_dir.mkdir(parents=True, exist_ok=True)

    match = _GITHUB_RE.match(url.strip())
    if match:
        owner, repo_name = match.groups()
        candidates = [
            f"https://codeload.github.com/{owner}/{repo_name}/tar.gz/refs/heads/{branch}",
            f"https://codeload.github.com/{owner}/{repo_name}/tar.gz/HEAD",
        ]
        try:
            async with httpx.AsyncClient(follow_redirects=True, timeout=45.0) as client:
                tar_bytes: bytes | None = None
                last_status: int | None = None
                for tar_url in candidates:
                    resp = await client.get(tar_url)
                    last_status = resp.status_code
                    if resp.status_code == 200:
                        tar_bytes = resp.content
                        break
                if tar_bytes is None:
                    raise RuntimeError(
                        f"Failed to download repository archive from GitHub ({url}, status={last_status})"
                    )

                try:
                    with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:gz") as tf:
                        dest_resolved = dest_dir.resolve()
                        for member in tf.getmembers():
                            if not member.isfile():
                                continue
                            parts = Path(member.name).parts
                            if len(parts) <= 1:
                                continue
                            rel = Path(*parts[1:])
                            if rel.is_absolute() or ".." in rel.parts:
                                continue
                            target = (dest_dir / rel).resolve()
                            if not str(target).startswith(str(dest_resolved)):
                                continue
                            target.parent.mkdir(parents=True, exist_ok=True)
                            src = tf.extractfile(member)
                            if src is not None:
                                with src, open(target, "wb") as out:
                                    shutil.copyfileobj(src, out)
                except (tarfile.TarError, OSError) as exc:
                    raise RuntimeError(f"Failed to extract repository archive for {url}: {exc}") from exc

                commit_sha: str | None = None
                try:
                    api_resp = await client.get(
                        f"https://api.github.com/repos/{owner}/{repo_name}/commits/{branch}",
                        headers={"Accept": "application/vnd.github+json"},
                        timeout=5.0,
                    )
                    if api_resp.status_code == 200:
                        commit_sha = api_resp.json().get("sha")
                except httpx.HTTPError:
                    pass
                return commit_sha, branch
        except httpx.HTTPError as exc:
            raise RuntimeError(f"Network error downloading repository {url}: {exc}") from exc

    if shutil.which("git"):
        os.environ.setdefault("GIT_PYTHON_REFRESH", "quiet")
        from git import Repo, GitCommandError

        def _clone_sync():
            cloned = Repo.clone_from(url, str(dest_dir), depth=1)
            sha = cloned.head.commit.hexsha if cloned.head and cloned.head.is_valid() else None
            active_branch = cloned.active_branch.name if cloned.active_branch else branch
            return sha, active_branch

        try:
            return await asyncio.to_thread(_clone_sync)
        except GitCommandError as exc:
            raise RuntimeError(f"Git clone failed for {url}: {exc.stderr or exc}") from exc

    raise RuntimeError("Repository must be a public GitHub URL when git is unavailable")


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
                commit_sha, default_branch = await fetch_repo_to_dir(repo.url, repo.branch or "main", clone_path)
                repo.local_path = str(clone_path)
                if commit_sha:
                    repo.commit_sha = commit_sha
                if default_branch:
                    repo.default_branch = default_branch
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
