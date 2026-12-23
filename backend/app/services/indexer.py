import hashlib
import uuid
import re
from pathlib import Path
from collections import Counter
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.file import FileNode


LANGUAGE_MAP = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".go": "go",
    ".rs": "rust",
    ".java": "java",
    ".rb": "ruby",
    ".php": "php",
    ".cs": "csharp",
    ".cpp": "cpp",
    ".c": "c",
    ".h": "c",
    ".swift": "swift",
    ".kt": "kotlin",
    ".scala": "scala",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".vue": "vue",
    ".svelte": "svelte",
    ".html": "html",
    ".css": "css",
    ".scss": "scss",
    ".less": "less",
    ".sql": "sql",
    ".sh": "shell",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".json": "json",
    ".xml": "xml",
    ".md": "markdown",
    ".toml": "toml",
    ".ini": "ini",
    ".cfg": "ini",
    ".dockerfile": "dockerfile",
}

FRAMEWORK_PATTERNS = {
    # Python
    "Django": {"files": ["manage.py", "django/__init__.py"], "configs": ["requirements.txt", "pyproject.toml"]},
    "FastAPI": {"files": [], "patterns": ["from fastapi", "import fastapi"]},
    "Flask": {"files": [], "patterns": ["from flask", "import flask"]},
    "React": {"files": [], "configs": ["package.json"], "patterns": ["react", "react-dom"]},
    "Next.js": {"files": ["next.config.js", "next.config.ts", "next.config.mjs"]},
    "Vue": {"files": [], "patterns": ["vue"]},
    "Svelte": {"extensions": [".svelte"]},
    "Express": {"configs": ["package.json"], "patterns": ["express"]},
    "Spring Boot": {"configs": ["pom.xml", "build.gradle"], "files": []},
    "Rails": {"files": ["Gemfile", "config/routes.rb"], "patterns": ["rails"]},
    "Laravel": {"files": ["artisan"], "configs": ["composer.json"]},
    "ASP.NET": {"extensions": [".cshtml", ".aspx"], "configs": ["*.csproj"]},
    "Go Gin": {"patterns": ["github.com/gin-gonic/gin"]},
    "Actix": {"patterns": ["actix-web"]},
    "Tauri": {"configs": ["tauri.conf.json"]},
    "Electron": {"configs": ["package.json"], "patterns": ["electron"]},
    "Tailwind CSS": {"configs": ["tailwind.config.js", "tailwind.config.ts"]},
}

SKIP_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv",
    "dist", "build", ".next", ".cache", ".tox", "env",
    ".eggs", "egg-info", "site-packages", "vendor", ".bundle",
}

SKIP_EXT = {
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".woff",
    ".woff2", ".ttf", ".eot", ".mp4", ".mp3", ".pdf", ".zip",
    ".tar", ".gz", ".bz2", ".7z", ".exe", ".dll", ".so",
    ".dylib", ".bin", ".dat", ".pickle", ".pyc", ".pyo",
}

IMPORT_PATTERNS = {
    "python": [r'^import\s+(\S+)', r'^from\s+(\S+)\s+import'],
    "javascript": [
        r"require\(['\"]([^'\"]+)['\"]\)",
        r"import\s+.*\s+from\s+['\"]([^'\"]+)['\"]",
    ],
    "typescript": [
        r"import\s+.*\s+from\s+['\"]([^'\"]+)['\"]",
        r"import\s+['\"]([^'\"]+)['\"]",
    ],
    "go": [r'import\s+[\(]?[\s\S]*?["]([^"]+)["]'],
    "rust": [r"use\s+(\S+)"],
    "java": [r"import\s+([^;]+)"],
    "ruby": [r"require\s+['\"]([^'\"]+)['\"]"],
    "php": [r"use\s+([^;]+)"],
    "csharp": [r"using\s+([^;]+)"],
    "cpp": [r'#include\s+[<"]([^">]+)[">]'],
}


class IndexerService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def index_repository(self, repo_id: uuid.UUID, repo_path: str):
        """Walk repository directory, detect languages, parse structure, store files."""
        path = Path(repo_path)
        files_to_insert = []
        language_stats = Counter()
        total_size = 0

        for filepath in path.rglob("*"):
            if filepath.is_dir():
                continue
            # Skip ignored directories
            rel_path = filepath.relative_to(path)
            parts = set(rel_path.parts)
            if SKIP_DIRS & parts:
                continue

            ext = filepath.suffix.lower()
            if ext in SKIP_EXT:
                continue

            try:
                content = filepath.read_bytes()
                size = len(content)
                total_size += size
            except (OSError, PermissionError):
                continue

            language = LANGUAGE_MAP.get(ext, "unknown")
            language_stats[language] += 1

            loc = 0
            deps = {}
            if language in IMPORT_PATTERNS:
                try:
                    text = content.decode("utf-8", errors="replace")
                    loc = len(text.splitlines())
                    patterns = IMPORT_PATTERNS[language]
                    imports = []
                    for pattern in patterns:
                        imports.extend(re.findall(pattern, text, re.MULTILINE))
                    deps = {"imports": list(set(imports)), "language": language}
                except UnicodeDecodeError:
                    loc = 0

            files_to_insert.append(
                {
                    "repository_id": repo_id,
                    "path": str(rel_path).replace("\\", "/"),
                    "directory": str(rel_path.parent).replace("\\", "/"),
                    "filename": rel_path.name,
                    "extension": ext,
                    "language": language,
                    "size_bytes": size,
                    "loc": loc,
                    "dependencies": deps if deps else None,
                    "content_hash": hashlib.sha256(content).hexdigest(),
                }
            )

        # Bulk insert
        batch_size = 500
        for i in range(0, len(files_to_insert), batch_size):
            batch = files_to_insert[i : i + batch_size]
            for f in batch:
                self.db.add(FileNode(**f))
            await self.db.flush()

        # Detect frameworks
        import os as _os
        frameworks = []
        for fw_name, indicators in FRAMEWORK_PATTERNS.items():
            files_check = indicators.get("files", [])
            configs_check = indicators.get("configs", [])
            ext_check = indicators.get("extensions", [])

            found = False
            for f in files_check:
                if _os.path.exists(_os.path.join(repo_path, f)):
                    found = True
                    break
            if not found:
                for cfg in configs_check:
                    if "*" in cfg:
                        import glob
                        if glob.glob(_os.path.join(repo_path, cfg)):
                            found = True
                            break
                    elif _os.path.exists(_os.path.join(repo_path, cfg)):
                        found = True
                        break
            if not found and ext_check:
                for filepath in path.rglob("*"):
                    if filepath.suffix.lower() in ext_check:
                        found = True
                        break
            if found:
                frameworks.append(fw_name)

        # Update repo metadata
        from app.models.repository import Repository

        repo = await self.db.get(Repository, repo_id)
        if repo:
            repo.file_count = len(files_to_insert)
            repo.total_size_bytes = total_size
            repo.language_stats = dict(language_stats)
            if frameworks:
                repo.language_stats["_frameworks"] = frameworks
            await self.db.flush()
