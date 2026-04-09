"""Tests for AI Provider module."""
from src.ai_provider.mock_ai import MockAIProvider
from src.ai_provider import create_provider
from src.config import AIConfig


def test_mock_provider_basic():
    """Mock provider should return default response."""
    provider = MockAIProvider("test response")
    result = provider.generate("system", "user")
    assert result == "test response"
    assert provider.call_count == 1


def test_mock_provider_async():
    """Mock provider should work asynchronously."""
    import asyncio
    provider = MockAIProvider("async response")
    result = asyncio.run(provider.generate_async("system", "user"))
    assert result == "async response"


def test_mock_provider_call_count():
    """Mock provider should track call count."""
    provider = MockAIProvider()
    provider.generate("s1", "u1")
    provider.generate("s2", "u2")
    provider.generate("s3", "u3")
    assert provider.call_count == 3


def test_mock_provider_last_prompts():
    """Mock provider should track last prompts."""
    provider = MockAIProvider()
    provider.generate("system prompt", "user message")
    assert provider.last_prompts == ("system prompt", "user message")


def test_mock_provider_reset():
    """Mock provider should reset correctly."""
    provider = MockAIProvider()
    provider.generate("s", "u")
    provider.reset()
    assert provider.call_count == 0
    assert provider.last_prompts == ("", "")


def test_mock_provider_override():
    """Mock provider should use override for keywords."""
    provider = MockAIProvider("default")
    provider.add_response_override("special", "special response")

    assert provider.generate("s", "normal message") == "default"
    assert provider.generate("s", "special keyword") == "special response"


def test_create_provider_mock():
    ai = AIConfig(provider="mock")
    provider = create_provider(ai)
    assert isinstance(provider, MockAIProvider)
