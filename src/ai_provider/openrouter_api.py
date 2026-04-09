"""OpenRouter API Provider implementation (OpenAI-compatible chat completions)."""
from __future__ import annotations

import json
import os
import random
import time
import urllib.error
import urllib.request
from typing import Any, Optional, cast

from .base import AIProvider


DEFAULT_INITIAL_RETRY_DELAY = 2.0
DEFAULT_MAX_RETRY_DELAY = 30.0
DEFAULT_RETRY_EXPONENTIAL_BASE = 2.0


class OpenRouterProvider(AIProvider):
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "openai/gpt-4o-mini",
        base_url: str = "https://openrouter.ai/api/v1",
        app_url: str = "",
        app_name: str = "",
        reasoning_enabled: bool = False,
        max_tokens: int = 4096,
        temperature: float = 0.8,
        max_retries: int = 5,
        initial_retry_delay: float = DEFAULT_INITIAL_RETRY_DELAY,
        max_retry_delay: float = DEFAULT_MAX_RETRY_DELAY,
        retry_exponential_base: float = DEFAULT_RETRY_EXPONENTIAL_BASE,
        request_timeout: int = 120,
    ):
        self.api_key = api_key or os.environ.get("OPENROUTER_API_KEY")
        if not self.api_key:
            raise ValueError(
                "OpenRouter API key is required. "
                "Set OPENROUTER_API_KEY environment variable or pass api_key parameter."
            )
        self.model_name = model
        self.base_url = base_url.rstrip("/")
        self.app_url = app_url
        self.app_name = app_name
        self.reasoning_enabled = reasoning_enabled
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.max_retries = max_retries
        self.initial_retry_delay = initial_retry_delay
        self.max_retry_delay = max_retry_delay
        self.retry_exponential_base = retry_exponential_base
        self.request_timeout = request_timeout

    def _calculate_backoff(self, attempt: int) -> float:
        exp_delay = self.initial_retry_delay * (self.retry_exponential_base ** attempt)
        exp_delay = min(exp_delay, self.max_retry_delay)
        jitter = random.uniform(-exp_delay * 0.25, exp_delay * 0.25)
        return max(0.1, exp_delay + jitter)

    def _post_json(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers: dict[str, str] = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json; charset=utf-8",
            "Accept": "application/json",
        }
        if self.app_url:
            headers["HTTP-Referer"] = self.app_url
        if self.app_name:
            headers["X-Title"] = self.app_name

        req = urllib.request.Request(url=url, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.request_timeout) as resp:
                raw = resp.read().decode("utf-8", "replace")
                return cast(dict[str, Any], json.loads(raw))
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", "replace")
            raise RuntimeError(f"HTTP {e.code}: {raw}") from e
        except urllib.error.URLError as e:
            raise RuntimeError(f"Network error: {e}") from e

    def _extract_content(self, data: dict[str, Any]) -> str:
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            raise RuntimeError("Malformed response: missing choices")
        choice0 = choices[0]
        if not isinstance(choice0, dict):
            raise RuntimeError("Malformed response: invalid choice")
        message = choice0.get("message")
        if isinstance(message, dict):
            content = message.get("content", "")
        else:
            content = ""
        if isinstance(content, str):
            return content.strip()
        if isinstance(content, list):
            parts: list[str] = []
            for part in content:
                if isinstance(part, dict) and isinstance(part.get("text"), str):
                    parts.append(part["text"])
                elif isinstance(part, str):
                    parts.append(part)
            return "\n".join(parts).strip()
        return str(content).strip()

    def generate(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        last_error: Optional[Exception] = None
        for attempt in range(self.max_retries):
            try:
                payload: dict[str, Any] = {
                    "model": self.model_name,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_message},
                    ],
                    "max_tokens": max_tokens or self.max_tokens,
                    "temperature": temperature or self.temperature,
                }
                if self.reasoning_enabled:
                    payload["reasoning"] = {"enabled": True}
                data = self._post_json("/chat/completions", payload)
                content = self._extract_content(data)
                if not content:
                    raise RuntimeError("Empty response from API")
                return content
            except Exception as e:
                last_error = e
                if attempt == self.max_retries - 1:
                    break
                time.sleep(self._calculate_backoff(attempt))
        raise RuntimeError(
            f"All {self.max_retries} retries failed. "
            f"Last error: {type(last_error).__name__}: {last_error}"
        )

    async def generate_async(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        return self.generate(system_prompt, user_message, max_tokens, temperature)
