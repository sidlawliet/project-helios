from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import AsyncIterator, Optional


@dataclass
class ChatMessage:
    role: str  # "system", "user", "assistant"
    content: str


@dataclass
class ChatResult:
    content: str
    finish_reason: Optional[str] = None


@dataclass
class ChatChunk:
    content: str
    finish_reason: Optional[str] = None


class AIProvider(ABC):
    """Abstract interface for all AI model providers."""

    @abstractmethod
    async def chat(
        self,
        messages: list[ChatMessage],
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 4096,
    ) -> ChatResult:
        ...

    @abstractmethod
    async def chat_stream(
        self,
        messages: list[ChatMessage],
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 4096,
    ) -> AsyncIterator[ChatChunk]:
        ...

    @abstractmethod
    async def count_tokens(self, messages: list[ChatMessage]) -> int:
        ...

    @abstractmethod
    async def close(self):
        ...


# Provider registry
_provider = None


def get_provider() -> AIProvider:
    global _provider
    if _provider is None:
        from app.providers.groq import GroqProvider

        _provider = GroqProvider()
    return _provider


def set_provider(provider: AIProvider):
    """Override provider (used for testing)."""
    global _provider
    _provider = provider
