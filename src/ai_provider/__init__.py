"""AI Provider module."""
import os
from dataclasses import dataclass

from .base import AIProvider
from .vertex_ai import VertexAIProvider
from .mock_ai import MockAIProvider
from .anthropic_api import AnthropicProvider
from .openrouter_api import OpenRouterProvider
from .zhipu_api import ZhipuProvider
from .composite import ProviderCandidate, ProviderGroup

from ..config import AIConfig


def _env_bool(key: str) -> bool | None:
    raw = os.environ.get(key)
    if raw is None:
        return None
    val = raw.strip().lower()
    if val in {"1", "true", "yes", "y", "on"}:
        return True
    if val in {"0", "false", "no", "n", "off"}:
        return False
    return None


def _env_str(key: str) -> str | None:
    val = os.environ.get(key)
    if val is None:
        return None
    s = val.strip()
    return s if s else None


def _tiered_env(prefix: str, name: str, tier: str | None) -> str | None:
    if tier:
        v = _env_str(f"{prefix}_{name}_{tier.upper()}")
        if v:
            return v
    return _env_str(f"{prefix}_{name}")


def _parse_spec(spec: str) -> tuple[str, str | None]:
    raw = spec.strip()
    if not raw:
        raise ValueError("Empty provider spec")
    if ":" in raw:
        provider, tier = raw.split(":", 1)
        provider = provider.strip()
        tier = tier.strip()
        return provider, tier or None
    return raw, None


def _create_vertexai(ai: AIConfig, tier: str | None) -> AIProvider:
    model = _tiered_env("VERTEXAI", "MODEL", tier) or ai.model
    fallback_model = _tiered_env("VERTEXAI", "FALLBACK_MODEL", tier) or ai.fallback_model
    return VertexAIProvider(
        project_id=ai.project_id,
        model=model,
        fallback_model=fallback_model,
        location=ai.location,
        max_retries=ai.max_retries,
        initial_retry_delay=ai.initial_retry_delay,
        max_retry_delay=ai.max_retry_delay,
        retry_exponential_base=ai.retry_exponential_base,
        request_timeout=ai.request_timeout,
        connection_pool_size=ai.connection_pool_size,
        connection_pool_timeout=ai.connection_pool_timeout,
        credentials_path=ai.credentials_path or None,
    )


def _create_openrouter(ai: AIConfig, tier: str | None) -> AIProvider:
    reasoning_enabled = _env_bool("OPENROUTER_REASONING_ENABLED")
    model_name = _tiered_env("OPENROUTER", "MODEL", tier) or ai.openrouter_model
    base_url = _tiered_env("OPENROUTER", "BASE_URL", tier) or ai.openrouter_base_url
    app_url = _tiered_env("OPENROUTER", "APP_URL", tier) or ai.openrouter_app_url
    app_name = _tiered_env("OPENROUTER", "APP_NAME", tier) or ai.openrouter_app_name

    max_retries = ai.max_retries
    max_retry_delay = ai.max_retry_delay
    if model_name == "openrouter/free" or model_name.endswith(":free"):
        max_retries = max(max_retries, 12)
        max_retry_delay = max(max_retry_delay, 90.0)

    return OpenRouterProvider(
        api_key=ai.openrouter_api_key or None,
        model=model_name,
        base_url=base_url,
        app_url=app_url,
        app_name=app_name,
        reasoning_enabled=reasoning_enabled if reasoning_enabled is not None else ai.openrouter_reasoning_enabled,
        max_tokens=ai.max_tokens,
        temperature=ai.temperature,
        max_retries=max_retries,
        initial_retry_delay=ai.initial_retry_delay,
        max_retry_delay=max_retry_delay,
        retry_exponential_base=ai.retry_exponential_base,
        request_timeout=ai.request_timeout,
    )


def _create_zhipu(ai: AIConfig, tier: str | None) -> AIProvider:
    thinking_enabled = _env_bool("ZHIPU_THINKING_ENABLED")
    model_name = _tiered_env("ZHIPU", "MODEL", tier) or ai.zhipu_model
    base_url = _tiered_env("ZHIPU", "BASE_URL", tier) or ai.zhipu_base_url
    return ZhipuProvider(
        api_key=ai.zhipu_api_key or None,
        model=model_name,
        base_url=base_url,
        thinking_enabled=thinking_enabled if thinking_enabled is not None else ai.zhipu_thinking_enabled,
        max_tokens=ai.max_tokens,
        temperature=ai.temperature,
        max_retries=ai.max_retries,
        initial_retry_delay=ai.initial_retry_delay,
        max_retry_delay=ai.max_retry_delay,
        retry_exponential_base=ai.retry_exponential_base,
        request_timeout=ai.request_timeout,
    )


def create_provider_from_spec(ai: AIConfig, spec: str) -> AIProvider:
    provider, tier = _parse_spec(spec)
    if provider == "vertexai":
        return _create_vertexai(ai, tier)
    if provider == "openrouter":
        return _create_openrouter(ai, tier)
    if provider == "zhipu":
        return _create_zhipu(ai, tier)
    if provider == "anthropic":
        return create_provider(ai, provider_override="anthropic")
    if provider == "mock":
        return MockAIProvider()
    raise ValueError(f"Unknown provider in spec: {provider}")


def _parse_specs_list(raw: str) -> list[str]:
    specs = []
    for part in raw.split(","):
        s = part.strip()
        if s:
            specs.append(s)
    return specs


def create_provider_group_from_env(
    ai: AIConfig,
    specs_env_key: str,
    mode_env_key: str,
    judge_env_key: str,
    default_mode: str = "fallback",
) -> AIProvider | None:
    specs_raw = _env_str(specs_env_key)
    if not specs_raw:
        return None
    mode = _env_str(mode_env_key) or default_mode
    judge_spec = _env_str(judge_env_key)

    candidates: list[ProviderCandidate] = []
    for spec in _parse_specs_list(specs_raw):
        try:
            p = create_provider_from_spec(ai, spec)
            candidates.append(ProviderCandidate(label=spec, provider=p))
        except Exception:
            continue

    if not candidates:
        return None

    judge_provider = None
    if judge_spec:
        try:
            judge_provider = create_provider_from_spec(ai, judge_spec)
        except Exception:
            judge_provider = None

    return ProviderGroup(
        candidates=candidates,
        mode=mode,
        judge_provider=judge_provider,
    )


@dataclass(frozen=True)
class MultiTaskProviders:
    player: AIProvider
    facilitator: AIProvider
    facilitator_final: AIProvider
    expert: AIProvider
    topic: AIProvider


def create_multi_task_providers(ai: AIConfig) -> MultiTaskProviders | None:
    enabled = _env_bool("DND_MULTI_MODEL_ENABLED")
    if enabled is not True:
        return None

    player = create_provider_group_from_env(
        ai,
        "DND_TASK_PLAYER_SPEECH",
        "DND_TASK_PLAYER_SPEECH_MODE",
        "DND_TASK_PLAYER_SPEECH_JUDGE",
    )
    facilitator = create_provider_group_from_env(
        ai,
        "DND_TASK_FACILITATOR",
        "DND_TASK_FACILITATOR_MODE",
        "DND_TASK_FACILITATOR_JUDGE",
    )
    facilitator_final = create_provider_group_from_env(
        ai,
        "DND_TASK_FACILITATOR_FINAL",
        "DND_TASK_FACILITATOR_FINAL_MODE",
        "DND_TASK_FACILITATOR_FINAL_JUDGE",
    )
    expert = create_provider_group_from_env(
        ai,
        "DND_TASK_EXPERT",
        "DND_TASK_EXPERT_MODE",
        "DND_TASK_EXPERT_JUDGE",
        default_mode="vote",
    )
    topic = create_provider_group_from_env(
        ai,
        "DND_TASK_TOPIC",
        "DND_TASK_TOPIC_MODE",
        "DND_TASK_TOPIC_JUDGE",
    )

    if not all([player, facilitator, facilitator_final, expert, topic]):
        return None

    return MultiTaskProviders(
        player=player,
        facilitator=facilitator,
        facilitator_final=facilitator_final,
        expert=expert,
        topic=topic,
    )


def create_provider(ai: AIConfig, provider_override: str | None = None) -> AIProvider:
    provider = provider_override or ai.provider

    if provider == "mock":
        return MockAIProvider()

    if provider == "anthropic":
        return AnthropicProvider(
            api_key=ai.anthropic_api_key or None,
            model=ai.anthropic_model,
            max_tokens=ai.max_tokens,
            temperature=ai.temperature,
            max_retries=ai.max_retries,
            initial_retry_delay=ai.initial_retry_delay,
            max_retry_delay=ai.max_retry_delay,
            retry_exponential_base=ai.retry_exponential_base,
            request_timeout=ai.request_timeout,
        )

    if provider == "openrouter":
        return _create_openrouter(ai, tier=None)

    if provider == "zhipu":
        return _create_zhipu(ai, tier=None)

    if provider == "vertexai":
        return _create_vertexai(ai, tier=None)

    if provider == "multi":
        multi = create_multi_task_providers(ai)
        if not multi:
            raise ValueError(
                "Multi provider enabled but not configured. "
                "Set DND_MULTI_MODEL_ENABLED=true and DND_TASK_* env vars."
            )
        return multi.player

    raise ValueError(f"Unknown AI provider: {provider}")


__all__ = [
    "AIProvider",
    "VertexAIProvider",
    "MockAIProvider",
    "AnthropicProvider",
    "OpenRouterProvider",
    "ZhipuProvider",
    "ProviderGroup",
    "ProviderCandidate",
    "create_provider",
    "create_provider_from_spec",
    "create_provider_group_from_env",
    "create_multi_task_providers",
    "MultiTaskProviders",
]
