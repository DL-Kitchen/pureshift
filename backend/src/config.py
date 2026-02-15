from enum import Enum

from pydantic_settings import BaseSettings


class AIProvider(str, Enum):
    GEMINI = "gemini"
    CLAUDE = "claude"
    OLLAMA = "ollama"


class Settings(BaseSettings):
    app_name: str = "PureShift"
    app_version: str = "0.1.0"
    debug: bool = False

    # AI Provider selection
    ai_provider: AIProvider = AIProvider.GEMINI

    # Gemini API
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"

    # Claude Code (uses `claude -p` CLI)
    claude_model: str = "sonnet"  # sonnet, opus, haiku

    # Ollama (local models)
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"

    # Database
    database_url: str = "sqlite+aiosqlite:///pureshift.db"

    # OpenAlex
    openalex_email: str = ""  # polite pool gets faster responses

    model_config = {"env_prefix": "PURESHIFT_", "env_file": ".env"}


settings = Settings()
