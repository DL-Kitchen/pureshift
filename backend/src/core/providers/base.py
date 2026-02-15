from abc import ABC, abstractmethod


class AIProviderBase(ABC):
    """Base class for AI providers."""

    @abstractmethod
    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Generate a response given system and user prompts."""

    @abstractmethod
    async def generate_with_history(
        self,
        system_prompt: str,
        history: list[dict[str, str]],
        user_prompt: str,
    ) -> str:
        """Generate a response with conversation history.

        history: list of {"role": "user"|"assistant", "text": "..."}
        """
