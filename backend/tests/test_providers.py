from unittest.mock import AsyncMock, patch

import pytest

from src.core import ai_engine
from src.core.providers.base import AIProviderBase


class MockProvider(AIProviderBase):
    """Test provider that returns canned responses."""

    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        return f"Mock response to: {user_prompt[:50]}"

    async def generate_with_history(
        self, system_prompt: str, history: list[dict[str, str]], user_prompt: str
    ) -> str:
        return f"Mock history response ({len(history)} msgs): {user_prompt[:50]}"


@pytest.fixture(autouse=True)
def reset_engine():
    """Reset provider singleton before each test."""
    ai_engine.reset_provider()
    yield
    ai_engine.reset_provider()


@pytest.mark.asyncio
async def test_generate_uses_provider():
    ai_engine._provider = MockProvider()
    result = await ai_engine.generate("system", "What about microplastics?")
    assert "Mock response" in result
    assert "microplastics" in result


@pytest.mark.asyncio
async def test_generate_with_history_uses_provider():
    ai_engine._provider = MockProvider()
    history = [
        {"role": "user", "text": "first message"},
        {"role": "assistant", "text": "first response"},
    ]
    result = await ai_engine.generate_with_history("system", history, "follow up")
    assert "2 msgs" in result


def test_reset_provider():
    ai_engine._provider = MockProvider()
    assert ai_engine._provider is not None
    ai_engine.reset_provider()
    assert ai_engine._provider is None


@patch("src.core.providers.claude_code.shutil.which", return_value="/usr/bin/claude")
def test_claude_provider_init(mock_which):
    from src.core.providers.claude_code import ClaudeCodeProvider

    provider = ClaudeCodeProvider()
    assert isinstance(provider, AIProviderBase)


def test_claude_provider_missing_cli():
    from src.core.providers.claude_code import ClaudeCodeProvider

    with patch("src.core.providers.claude_code.shutil.which", return_value=None):
        with pytest.raises(ValueError, match="Claude Code CLI not found"):
            ClaudeCodeProvider()


@patch("src.core.providers.claude_code.shutil.which", return_value="/usr/bin/claude")
@pytest.mark.asyncio
async def test_claude_provider_generate(mock_which):
    from src.core.providers.claude_code import ClaudeCodeProvider

    provider = ClaudeCodeProvider()

    mock_process = AsyncMock()
    mock_process.communicate.return_value = (b"AI response here", b"")
    mock_process.returncode = 0

    with patch("asyncio.create_subprocess_exec", return_value=mock_process):
        result = await provider.generate("system prompt", "user prompt")
    assert result == "AI response here"


@patch("src.core.providers.claude_code.shutil.which", return_value="/usr/bin/claude")
@pytest.mark.asyncio
async def test_claude_provider_error(mock_which):
    from src.core.providers.claude_code import ClaudeCodeProvider

    provider = ClaudeCodeProvider()

    mock_process = AsyncMock()
    mock_process.communicate.return_value = (b"", b"some error")
    mock_process.returncode = 1

    with patch("asyncio.create_subprocess_exec", return_value=mock_process):
        with pytest.raises(RuntimeError, match="Claude Code failed"):
            await provider.generate("system", "user")
