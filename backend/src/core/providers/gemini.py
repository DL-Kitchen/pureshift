from google import genai
from google.genai import types

from src.config import settings
from src.core.providers.base import AIProviderBase


class GeminiProvider(AIProviderBase):

    def __init__(self):
        if not settings.gemini_api_key:
            raise ValueError("PURESHIFT_GEMINI_API_KEY not configured")
        self._client = genai.Client(api_key=settings.gemini_api_key)

    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        response = self._client.models.generate_content(
            model=settings.gemini_model,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.7,
                max_output_tokens=4096,
            ),
        )
        return response.text

    async def generate_with_history(
        self,
        system_prompt: str,
        history: list[dict[str, str]],
        user_prompt: str,
    ) -> str:
        contents = []
        for msg in history:
            role = "model" if msg["role"] == "assistant" else msg["role"]
            contents.append(
                types.Content(role=role, parts=[types.Part.from_text(text=msg["text"])])
            )
        contents.append(
            types.Content(role="user", parts=[types.Part.from_text(text=user_prompt)])
        )
        response = self._client.models.generate_content(
            model=settings.gemini_model,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.7,
                max_output_tokens=4096,
            ),
        )
        return response.text
