from src.config import AIProvider, settings
from src.core.providers.base import AIProviderBase

_provider: AIProviderBase | None = None


def get_provider() -> AIProviderBase:
    """Get or create the configured AI provider (singleton)."""
    global _provider
    if _provider is not None:
        return _provider
    _provider = _create_provider(settings.ai_provider)
    return _provider


def _create_provider(provider_type: AIProvider) -> AIProviderBase:
    if provider_type == AIProvider.GEMINI:
        from src.core.providers.gemini import GeminiProvider

        return GeminiProvider()
    elif provider_type == AIProvider.CLAUDE:
        from src.core.providers.claude_code import ClaudeCodeProvider

        return ClaudeCodeProvider()
    elif provider_type == AIProvider.OLLAMA:
        from src.core.providers.ollama import OllamaProvider

        return OllamaProvider()
    else:
        raise ValueError(f"Unknown AI provider: {provider_type}")


def reset_provider() -> None:
    """Reset the provider singleton (useful for testing or config changes)."""
    global _provider
    _provider = None


async def generate(system_prompt: str, user_prompt: str) -> str:
    """Generate a response using the configured AI provider."""
    provider = get_provider()
    return await provider.generate(system_prompt, user_prompt)


async def generate_with_history(
    system_prompt: str,
    history: list[dict[str, str]],
    user_prompt: str,
) -> str:
    """Generate a response with conversation history."""
    provider = get_provider()
    return await provider.generate_with_history(system_prompt, history, user_prompt)
