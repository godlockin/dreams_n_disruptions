"""Anthropic Claude API Provider implementation with enhanced retry logic."""
import os
import random
import time
from typing import Optional

from .base import AIProvider


# Default retry configuration
DEFAULT_INITIAL_RETRY_DELAY = 2.0
DEFAULT_MAX_RETRY_DELAY = 30.0
DEFAULT_RETRY_EXPONENTIAL_BASE = 2.0


class AnthropicProvider(AIProvider):
    """Anthropic Claude API Provider with enhanced retry logic."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "claude-sonnet-4-20250514",
        max_tokens: int = 4096,
        temperature: float = 0.8,
        max_retries: int = 5,
        initial_retry_delay: float = DEFAULT_INITIAL_RETRY_DELAY,
        max_retry_delay: float = DEFAULT_MAX_RETRY_DELAY,
        retry_exponential_base: float = DEFAULT_RETRY_EXPONENTIAL_BASE,
        request_timeout: int = 120,
    ):
        """Initialize Anthropic Provider.

        Args:
            api_key: Anthropic API key (defaults to ANTHROPIC_API_KEY env var)
            model: Model name (default: claude-sonnet-4-20250514)
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            max_retries: Maximum retry attempts
            initial_retry_delay: Initial delay between retries (seconds)
            max_retry_delay: Maximum delay between retries (seconds)
            retry_exponential_base: Base for exponential backoff
            request_timeout: Request timeout (seconds)
        """
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError(
                "Anthropic API key is required. "
                "Set ANTHROPIC_API_KEY environment variable or pass api_key parameter."
            )
        self.model_name = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.max_retries = max_retries
        self.initial_retry_delay = initial_retry_delay
        self.max_retry_delay = max_retry_delay
        self.retry_exponential_base = retry_exponential_base
        self.request_timeout = request_timeout
        self._client: Optional[object] = None

    @property
    def client(self) -> object:
        """Lazy-load the Anthropic client."""
        if self._client is None:
            try:
                from anthropic import Anthropic
                self._client = Anthropic(api_key=self.api_key)
            except ImportError as e:
                raise ImportError(
                    "anthropic package is required. Install with: uv add anthropic"
                ) from e
        return self._client  # type: ignore

    def _build_message(self, system_prompt: str, user_message: str) -> str:
        """Build user message with system context."""
        return f"""<system>
{system_prompt}
</system>

<user>
{user_message}
</user>

请用第一人称从你的角色视角回应。"""

    def _calculate_backoff(self, attempt: int) -> float:
        """Calculate exponential backoff delay with jitter.

        Uses exponential backoff with full jitter to prevent thundering herd.
        Formula: min(max_delay, base_delay * (base ^ attempt)) + random_jitter
        """
        # Exponential backoff
        exp_delay = self.initial_retry_delay * (self.retry_exponential_base ** attempt)
        # Cap at max delay
        exp_delay = min(exp_delay, self.max_retry_delay)
        # Add jitter (±25% randomness)
        jitter = random.uniform(-exp_delay * 0.25, exp_delay * 0.25)
        return max(0.1, exp_delay + jitter)

    def _is_rate_limit_error(self, error: Exception) -> bool:
        """Check if error is a rate limit error."""
        # Anthropic raises RateLimitError with status code 429
        error_type = type(error).__name__
        return error_type == "RateLimitError" or (
            hasattr(error, "status_code") and getattr(error, "status_code", None) == 429
        )

    def _is_server_error(self, error: Exception) -> bool:
        """Check if error is a server error."""
        error_type = type(error).__name__
        return error_type in ("APIError", "InternalServerError", "ServiceUnavailableError") or (
            hasattr(error, "status_code") and getattr(error, "status_code", 500) >= 500
        )

    def _is_timeout_error(self, error: Exception) -> bool:
        """Check if error is a timeout error."""
        error_type = type(error).__name__
        return error_type in ("Timeout", "APITimeoutError")

    def generate(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        """Generate text with enhanced retry logic.

        Args:
            system_prompt: System prompt for the AI
            user_message: User message
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature

        Returns:
            Generated text response
        """
        last_error: Optional[Exception] = None
        rate_limit_errors = 0
        server_errors = 0
        timeout_errors = 0
        other_errors = 0

        for attempt in range(self.max_retries):
            try:
                from anthropic import APIError

                client = self.client  # type: ignore
                message = client.messages.create(
                    model=self.model_name,
                    max_tokens=max_tokens or self.max_tokens,
                    temperature=temperature or self.temperature,
                    system=system_prompt,
                    messages=[
                        {"role": "user", "content": user_message}
                    ],
                )

                if not message.content:
                    raise RuntimeError("Empty response from API")

                # Extract text from content blocks
                text_content = ""
                for block in message.content:
                    if hasattr(block, "type") and block.type == "text":
                        text_content += block.text
                    elif isinstance(block, dict) and block.get("type") == "text":
                        text_content += block.get("text", "")

                if not text_content:
                    # Fallback: try to get text directly
                    text_content = str(message.content)

                return text_content.strip()

            except Exception as e:  # noqa: PERF203 # pylint: disable=broad-exception-caught
                last_error = e

                if self._is_rate_limit_error(e):
                    rate_limit_errors += 1
                    delay = self._calculate_backoff(attempt)
                    print(f"[Rate Limit] Attempt {attempt + 1}/{self.max_retries} failed. "
                          f"Retrying in {delay:.1f}s (rate_limit_errors={rate_limit_errors})")
                    time.sleep(delay)

                elif self._is_server_error(e):
                    server_errors += 1
                    delay = self._calculate_backoff(attempt) * 1.5
                    print(f"[Server Error] Attempt {attempt + 1}/{self.max_retries} failed. "
                          f"Retrying in {delay:.1f}s (server_errors={server_errors})")
                    time.sleep(delay)

                elif self._is_timeout_error(e):
                    timeout_errors += 1
                    delay = self._calculate_backoff(attempt) * 2.0
                    print(f"[Timeout] Attempt {attempt + 1}/{self.max_retries} failed. "
                          f"Retrying in {delay:.1f}s (timeout_errors={timeout_errors})")
                    time.sleep(delay)

                else:
                    other_errors += 1
                    delay = self._calculate_backoff(attempt)
                    print(f"[Error] Attempt {attempt + 1}/{self.max_retries} failed: {type(e).__name__}. "
                          f"Retrying in {delay:.1f}s (other_errors={other_errors})")
                    time.sleep(delay)

        raise RuntimeError(f"All {self.max_retries} retries failed. "
                          f"Last error: {type(last_error).__name__}: {last_error}")

    async def generate_async(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        """Generate text asynchronously.

        Note: Current implementation uses sync client in async wrapper.
        For true async, use anthropic.AsyncAnthropic client.

        Args:
            system_prompt: System prompt for the AI
            user_message: User message
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature

        Returns:
            Generated text response
        """
        return self.generate(system_prompt, user_message, max_tokens, temperature)

    async def generate_batch_async(
        self,
        requests: list[tuple[str, str, int, float]],
        max_concurrent: int = 5,
    ) -> list[str]:
        """Generate text for multiple requests concurrently with rate limiting.

        Args:
            requests: List of (system_prompt, user_message, max_tokens, temperature) tuples
            max_concurrent: Maximum concurrent requests (default: 5)

        Returns:
            List of generated responses in the same order as requests
        """
        import asyncio

        semaphore = asyncio.Semaphore(max_concurrent)

        async def _generate_with_semaphore(
            system_prompt: str,
            user_message: str,
            max_tokens: int,
            temperature: float,
        ) -> str:
            async with semaphore:
                try:
                    return await self.generate_async(
                        system_prompt, user_message, max_tokens, temperature
                    )
                except Exception as e:  # noqa: PERF203 # pylint: disable=broad-exception-caught
                    # Return error message instead of failing entire batch
                    return f"[ERROR: {type(e).__name__}: {str(e)[:100]}]"

        # Generate all requests concurrently with rate limiting
        tasks = [
            _generate_with_semaphore(*req)
            for req in requests
        ]

        return await asyncio.gather(*tasks)
