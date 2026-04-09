"""Configuration module with Pydantic validation."""
import os
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, field_validator


class ConfigValidationError(Exception):
    """Configuration validation error."""
    pass


class GameConfig(BaseModel):
    """Game configuration."""
    topic: str = Field(..., description="游戏核心议题")
    players_count: int = Field(default=8, ge=4, le=20)
    language: Literal["zh", "en"] = Field(default="zh")


class PersonasConfig(BaseModel):
    """Personas database configuration."""
    database: str = Field(default="./data/personas.db")
    total: int = Field(default=100, ge=8)
    diversity_check: bool = Field(default=True)


class CardsConfig(BaseModel):
    """Cards database configuration."""
    database: str = Field(default="./data/cards.json")


class AIConfig(BaseModel):
    """AI provider configuration."""
    provider: Literal["vertexai", "anthropic", "openrouter", "zhipu", "multi", "mock"] = Field(
        default="vertexai"
    )
    model: str = Field(default="gemini-3.0-flash")
    fallback_model: str = Field(default="gemini-2.5-flash")
    project_id: str = Field(default="")
    location: str = Field(default="global")
    max_retries: int = Field(default=5, ge=1)
    max_tokens: int = Field(default=4096, ge=100)
    temperature: float = Field(default=0.8, ge=0.0, le=2.0)
    # Enhanced retry configuration
    initial_retry_delay: float = Field(default=2.0, gt=0)
    max_retry_delay: float = Field(default=30.0, gt=0)
    retry_exponential_base: float = Field(default=2.0, gt=1)
    request_timeout: int = Field(default=120, gt=0)
    # Connection pool configuration for better performance
    connection_pool_size: int = Field(default=10, ge=1, le=100)
    connection_pool_timeout: int = Field(default=30, gt=0)
    # Service account credentials path
    credentials_path: str = Field(default="", description="Path to GCP service account credentials JSON file")
    # Anthropic-specific configuration
    anthropic_api_key: str = Field(default="", description="Anthropic API key (defaults to ANTHROPIC_API_KEY env var)")
    anthropic_model: str = Field(default="claude-sonnet-4-20250514", description="Anthropic model name")
    # OpenRouter-specific configuration
    openrouter_api_key: str = Field(
        default="",
        description="OpenRouter API key (defaults to OPENROUTER_API_KEY env var)",
    )
    openrouter_model: str = Field(
        default="openai/gpt-4o-mini",
        description="OpenRouter model name, e.g. openai/gpt-4o-mini",
    )
    openrouter_base_url: str = Field(
        default="https://openrouter.ai/api/v1",
        description="OpenRouter API base URL",
    )
    openrouter_app_url: str = Field(
        default="",
        description="Optional: HTTP-Referer header value for OpenRouter",
    )
    openrouter_app_name: str = Field(
        default="",
        description="Optional: X-Title header value for OpenRouter",
    )
    openrouter_reasoning_enabled: bool = Field(
        default=False,
        description="If True, send reasoning.enabled=true in request body (OpenRouter-specific)",
    )
    # Zhipu (GLM)-specific configuration
    zhipu_api_key: str = Field(
        default="",
        description="Zhipu API key (defaults to ZHIPU_API_KEY env var)",
    )
    zhipu_model: str = Field(
        default="glm-4-plus",
        description="Zhipu model name, e.g. glm-4-plus",
    )
    zhipu_base_url: str = Field(
        default="https://open.bigmodel.cn/api/paas/v4",
        description="Zhipu BigModel API base URL",
    )
    zhipu_thinking_enabled: bool = Field(
        default=False,
        description="If True, send thinking.type=enabled in request body (Zhipu-specific)",
    )


class AnthropicConfig(BaseModel):
    """Anthropic-specific configuration."""
    api_key: str = Field(default="", description="Anthropic API key (defaults to ANTHROPIC_API_KEY env var)")
    model: str = Field(default="claude-sonnet-4-20250514", description="Anthropic model name")
    max_tokens: int = Field(default=4096, ge=100)
    temperature: float = Field(default=0.8, ge=0.0, le=2.0)
    max_retries: int = Field(default=5, ge=1)

    @field_validator("api_key")
    @classmethod
    def use_env_api_key(cls, v: str) -> str:
        """Use ANTHROPIC_API_KEY environment variable if api_key is empty."""
        if v:
            return v
        return os.environ.get("ANTHROPIC_API_KEY", "")


class OutputConfig(BaseModel):
    """Output configuration."""
    path: str = Field(default="./output")
    formats: list[Literal["markdown", "json"]] = Field(
        default_factory=lambda: ["markdown", "json"]
    )


class Config(BaseModel):
    """Main configuration."""
    game: GameConfig
    personas: PersonasConfig = Field(default_factory=PersonasConfig)
    cards: CardsConfig = Field(default_factory=CardsConfig)
    ai: AIConfig
    output: OutputConfig = Field(default_factory=OutputConfig)

    model_config = {"protected_namespaces": ()}


def _load_dotenv(dotenv_path: Path) -> None:
    if not dotenv_path.exists():
        return

    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def load_config(config_path: str = "config.yaml") -> Config:
    """Load configuration from YAML file."""
    path = Path(config_path)
    if not path.exists():
        raise ConfigValidationError(f"Config file not found: {config_path}")

    _load_dotenv(path.parent / ".env")

    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    if not data:
        raise ConfigValidationError("Config file is empty")

    return Config(**data)


def validate_environment(config: Config, provider_override: str | None = None) -> list[str]:
    """
    Validate runtime environment.

    Returns a list of error messages. Empty list means all checks passed.
    """
    errors = []
    provider = provider_override or config.ai.provider

    # Check based on provider
    if provider == "vertexai":
        # GCP project ID
        if not config.ai.project_id:
            errors.append("Missing GCP_PROJECT_ID (set in config or GCP_PROJECT_ID env var)")

        # Service account key
        creds_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
        if creds_path and not Path(creds_path).exists():
            errors.append(f"Service account key not found: {creds_path}")
        elif not creds_path:
            default_key = Path("gcp-auth.json")
            if not default_key.exists():
                try:
                    import google.auth  # type: ignore

                    google.auth.default()
                except Exception:
                    errors.append(
                        "No Google credentials found. "
                        "Set GOOGLE_APPLICATION_CREDENTIALS, place gcp-auth.json in project root, "
                        "or run `gcloud auth application-default login`."
                    )

    elif provider == "anthropic":
        # Anthropic API key
        api_key = config.ai.anthropic_api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            errors.append("Missing ANTHROPIC_API_KEY (set in config.yaml or ANTHROPIC_API_KEY env var)")
    elif provider == "openrouter":
        api_key = config.ai.openrouter_api_key or os.environ.get("OPENROUTER_API_KEY")
        if not api_key:
            errors.append(
                "Missing OPENROUTER_API_KEY (set in config.yaml or OPENROUTER_API_KEY env var)"
            )
    elif provider == "zhipu":
        api_key = config.ai.zhipu_api_key or os.environ.get("ZHIPU_API_KEY")
        if not api_key:
            errors.append("Missing ZHIPU_API_KEY (set in config.yaml or ZHIPU_API_KEY env var)")
    elif provider == "multi":
        pass

    # Cards database
    cards_path = Path(config.cards.database)
    if not cards_path.exists():
        errors.append("Card database not found. Run `uv run python run.py --init` first.")

    # Personas database (only check if it should exist, i.e., not on first --init)
    personas_path = Path(config.personas.database)
    if personas_path.exists() and config.personas.total > 0:
        pass  # Will be created on --init

    return errors
