import json
import re
from abc import ABC, abstractmethod
from typing import Any
import structlog
from app.providers.base import AIProvider, ChatMessage

logger = structlog.get_logger(__name__)


def _extract_json(text: str) -> str | None:
    """Extract JSON from markdown fences or raw text."""
    # Pattern 1: ```json ... ```
    m = re.search(r"```(?:json)?\s*\n?([\s\S]*?)```", text)
    if m:
        return m.group(1).strip()
    # Pattern 2: standalone JSON object
    m = re.search(r"\{[\s\S]*\}", text)
    if m:
        return m.group(0)
    return None


class BaseAgent(ABC):
    """Base class for all AI analysis agents."""

    def __init__(self, role: str, provider: AIProvider):
        self.role = role
        self.provider = provider

    @staticmethod
    def format_files_context(context: dict, max_chars: int = 20000) -> str:
        """Build a token-bounded summary of repository paths and real file contents."""
        files = context.get("files", [])
        lines: list[str] = []
        used = 0
        for f in files[:35]:
            path = f.get("path", "")
            lang = f.get("language", "unknown")
            loc = f.get("loc", 0)
            content = (f.get("content") or "").strip()
            header = f"--- {path} ({lang}, {loc} lines) ---"
            if content and used + len(header) + 200 < max_chars:
                snippet = content[: min(2200, max_chars - used - len(header) - 20)]
                block = f"{header}\n{snippet}\n"
            else:
                block = f"- {path} ({lang}, {loc} lines)\n"
            lines.append(block)
            used += len(block)
        return "\n".join(lines)

    @abstractmethod
    def get_system_prompt(self) -> str:
        ...

    @abstractmethod
    def get_user_prompt(self, context: dict) -> str:
        ...

    async def analyze(self, context: dict) -> dict:
        system_prompt = self.get_system_prompt()
        user_prompt = self.get_user_prompt(context)

        # Attempt up to 2 times (first attempt, then retry with stricter prompt)
        for attempt in range(2):
            result = await self.provider.chat(
                messages=[ChatMessage(role="user", content=user_prompt)],
                system_prompt=system_prompt
                + ("\n\nIMPORTANT: Output ONLY valid JSON. No markdown, no code fences, no explanation."
                   if attempt > 0 else ""),
                temperature=0.2,
                max_tokens=4096,
            )

            content = result.content.strip()
            extracted = _extract_json(content)
            if extracted:
                try:
                    parsed = json.loads(extracted)
                    return parsed
                except json.JSONDecodeError:
                    logger.warning("agent_json_parse_failed", role=self.role, attempt=attempt)

        # All attempts failed — log and return empty
        logger.error("agent_all_attempts_failed", role=self.role, preview=content[:200])
        return {"findings": [], "summary": content, "raw": True, "_parse_error": True}


def create_agent(role: str, provider: AIProvider) -> BaseAgent:
    from app.agents.architecture import ArchitectureAgent
    from app.agents.code_review import CodeReviewAgent
    from app.agents.security import SecurityAgent
    from app.agents.performance import PerformanceAgent
    from app.agents.pr_generator import PRGeneratorAgent

    registry = {
        "architecture": ArchitectureAgent,
        "code_review": CodeReviewAgent,
        "security": SecurityAgent,
        "performance": PerformanceAgent,
        "pr_generator": PRGeneratorAgent,
    }

    agent_class = registry.get(role)
    if not agent_class:
        raise ValueError(f"Unknown agent role: {role}")
    return agent_class(provider)
