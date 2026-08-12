import asyncio
from typing import AsyncIterator, Optional
import httpx
import json
from app.providers.base import AIProvider, ChatMessage, ChatResult, ChatChunk
from app.config import settings


class GroqProvider(AIProvider):
    """Provider for Groq API (OpenAI-compatible)."""

    BASE_URL = "https://api.groq.com/openai/v1"

    def __init__(self):
        self.api_key = settings.GROQ_API_KEY
        self.base_url = settings.GROQ_API_BASE_URL or self.BASE_URL
        self._client: Optional[httpx.AsyncClient] = None
        self.model = settings.GROQ_MODEL_NAME

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=60.0,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
            )
        return self._client

    async def chat(
        self,
        messages: list[ChatMessage],
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 4096,
    ) -> ChatResult:
        client = await self._get_client()
        payload = {
            "model": self.model,
            "messages": self._build_messages(messages, system_prompt),
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }

        retryable_codes = {429, 502, 503}
        delays = [1, 4, 16]

        for attempt in range(len(delays) + 1):
            try:
                response = await client.post("/chat/completions", json=payload)
                response.raise_for_status()
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                finish_reason = data["choices"][0].get("finish_reason")
                return ChatResult(content=content, finish_reason=finish_reason)
            except httpx.HTTPStatusError as e:
                if e.response.status_code in retryable_codes and attempt < len(delays):
                    await asyncio.sleep(delays[attempt])
                    continue
                raise RuntimeError(
                    f"AI API error: {e.response.status_code} - {e.response.text}"
                ) from e
            except Exception as e:
                raise RuntimeError(f"AI request failed: {e}") from e

    async def chat_stream(
        self,
        messages: list[ChatMessage],
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 4096,
    ) -> AsyncIterator[ChatChunk]:
        client = await self._get_client()
        payload = {
            "model": self.model,
            "messages": self._build_messages(messages, system_prompt),
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True,
        }

        async with client.stream(
            "POST", "/chat/completions", json=payload
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data_str = line[6:]
                    if data_str == "[DONE]":
                        break
                    try:
                        data = json.loads(data_str)
                        delta = data.get("choices", [{}])[0].get("delta", {})
                        content = delta.get("content", "")
                        finish_reason = data.get("choices", [{}])[0].get(
                            "finish_reason"
                        )
                        if content or finish_reason:
                            yield ChatChunk(
                                content=content, finish_reason=finish_reason
                            )
                    except json.JSONDecodeError:
                        continue

    async def count_tokens(self, messages: list[ChatMessage]) -> int:
        """Approximate token count."""
        total = 0
        for msg in messages:
            total += len(msg.content.split()) * 1.3
        return int(total)

    def _build_messages(
        self, messages: list[ChatMessage], system_prompt: Optional[str] = None
    ) -> list[dict]:
        result = []
        if system_prompt:
            result.append({"role": "system", "content": system_prompt})
        for msg in messages:
            result.append({"role": msg.role, "content": msg.content})
        return result

    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None
