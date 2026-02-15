import httpx

from src.config import settings
from src.core.providers.base import AIProviderBase


class OllamaProvider(AIProviderBase):
    """Uses a local Ollama instance as AI backend.

    Requires Ollama running locally: https://ollama.ai
    """

    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        return await self._chat(messages)

    async def generate_with_history(
        self,
        system_prompt: str,
        history: list[dict[str, str]],
        user_prompt: str,
    ) -> str:
        messages = [{"role": "system", "content": system_prompt}]
        for msg in history:
            role = msg["role"] if msg["role"] == "user" else "assistant"
            messages.append({"role": role, "content": msg["text"]})
        messages.append({"role": "user", "content": user_prompt})
        return await self._chat(messages)

    async def _chat(self, messages: list[dict]) -> str:
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(
                f"{settings.ollama_url}/api/chat",
                json={
                    "model": settings.ollama_model,
                    "messages": messages,
                    "stream": False,
                    "options": {"temperature": 0.7},
                },
            )
            resp.raise_for_status()
        return resp.json()["message"]["content"]
