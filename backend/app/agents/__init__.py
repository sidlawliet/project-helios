from abc import ABC, abstractmethod
from typing import Any
from app.providers.base import AIProvider, ChatMessage


class BaseAgent(ABC):
    """Base class for all AI analysis agents."""

    def __init__(self, role: str, provider: AIProvider):
        self.role = role
        self.provider = provider

    @abstractmethod
    def get_system_prompt(self) -> str:
        ...

    @abstractmethod
    def get_user_prompt(self, context: dict) -> str:
        ...

    async def analyze(self, context: dict) -> dict:
        """Run analysis and return structured findings."""
        system_prompt = self.get_system_prompt()
        user_prompt = self.get_user_prompt(context)

        result = await self.provider.chat(
            messages=[ChatMessage(role="user", content=user_prompt)],
            system_prompt=system_prompt,
            temperature=0.2,
            max_tokens=4096,
        )

        import json
        try:
            content = result.content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            return json.loads(content.strip())
        except json.JSONDecodeError:
            return {"findings": [], "summary": result.content, "raw": True}


def create_agent(role: str, provider: AIProvider) -> BaseAgent:
    """Factory: create appropriate agent by role."""
    from app.agents.architecture import ArchitectureAgent
    from app.agents.code_review import CodeReviewAgent
    from app.agents.security import SecurityAgent
    from app.agents.performance import PerformanceAgent

    registry = {
        "architecture": ArchitectureAgent,
        "code_review": CodeReviewAgent,
        "security": SecurityAgent,
        "performance": PerformanceAgent,
    }

    agent_class = registry.get(role)
    if not agent_class:
        raise ValueError(f"Unknown agent role: {role}")
    return agent_class(provider)
