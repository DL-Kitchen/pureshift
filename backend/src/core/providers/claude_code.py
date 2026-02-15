import asyncio
import shutil

from src.config import settings
from src.core.providers.base import AIProviderBase


class ClaudeCodeProvider(AIProviderBase):
    """Uses the `claude` CLI (Claude Code) via `claude -p` as AI backend.

    Requires Claude Code to be installed and authenticated.
    Uses the user's existing Claude Code subscription (e.g., Max plan).
    """

    def __init__(self):
        if not shutil.which("claude"):
            raise ValueError(
                "Claude Code CLI not found. Install it: https://docs.anthropic.com/en/docs/claude-code"
            )

    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        prompt = f"{system_prompt}\n\n---\n\n{user_prompt}"
        return await self._run_claude(prompt)

    async def generate_with_history(
        self,
        system_prompt: str,
        history: list[dict[str, str]],
        user_prompt: str,
    ) -> str:
        parts = [system_prompt, "\n---\n\nCONVERSATION HISTORY:"]
        for msg in history:
            role_label = "USER" if msg["role"] == "user" else "ASSISTANT"
            parts.append(f"\n{role_label}: {msg['text']}")
        parts.append(f"\n\nUSER: {user_prompt}")
        prompt = "\n".join(parts)
        return await self._run_claude(prompt)

    async def _run_claude(self, prompt: str) -> str:
        cmd = ["claude", "-p", "--model", settings.claude_model]
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await process.communicate(input=prompt.encode())

        if process.returncode != 0:
            error_msg = stderr.decode().strip()
            raise RuntimeError(f"Claude Code failed (exit {process.returncode}): {error_msg}")

        return stdout.decode().strip()
