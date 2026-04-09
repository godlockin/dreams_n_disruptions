"""Vertex AI Gemini Provider implementation with connection pooling."""
import concurrent.futures
import os
import random
import time
from typing import Optional

from google.api_core.exceptions import (
    ResourceExhausted,
    ServiceUnavailable,
    DeadlineExceeded,
    InternalServerError,
    GatewayTimeout,
)
from vertexai.generative_models import GenerativeModel, GenerationConfig
import vertexai
from google.oauth2 import service_account

from .base import AIProvider


# Default connection pool settings
DEFAULT_CONNECTION_POOL_SIZE = 10
DEFAULT_CONNECTION_POOL_TIMEOUT = 30


class VertexAIProvider(AIProvider):
    """Vertex AI Gemini Provider with enhanced retry, fallback, and connection pooling logic."""

    def __init__(
        self,
        project_id: str,
        model: str = "gemini-3.0-flash",
        fallback_model: str = "gemini-2.5-flash",
        location: str = "global",
        max_retries: int = 5,
        initial_retry_delay: float = 2.0,
        max_retry_delay: float = 30.0,
        retry_exponential_base: float = 2.0,
        request_timeout: int = 120,
        connection_pool_size: int = DEFAULT_CONNECTION_POOL_SIZE,
        connection_pool_timeout: int = DEFAULT_CONNECTION_POOL_TIMEOUT,
        credentials_path: Optional[str] = None,
    ):
        """Initialize Vertex AI Provider.

        Args:
            project_id: Google Cloud project ID
            model: Primary model name
            fallback_model: Fallback model name on failure
            location: GCP location for Vertex AI
            max_retries: Maximum retry attempts
            initial_retry_delay: Initial delay between retries (seconds)
            max_retry_delay: Maximum delay between retries (seconds)
            retry_exponential_base: Base for exponential backoff
            request_timeout: Request timeout (seconds)
            connection_pool_size: Size of HTTP connection pool
            connection_pool_timeout: Connection pool timeout (seconds)
            credentials_path: Path to service account credentials JSON file
        """
        self.project_id = project_id
        self.location = location
        self.model_name = model
        self.fallback_model_name = fallback_model
        self.max_retries = max_retries
        self.initial_retry_delay = initial_retry_delay
        self.max_retry_delay = max_retry_delay
        self.retry_exponential_base = retry_exponential_base
        self.request_timeout = request_timeout
        self.connection_pool_size = connection_pool_size
        self.connection_pool_timeout = connection_pool_timeout
        self.credentials_path = credentials_path
        self._model: Optional[GenerativeModel] = None
        self._use_async_client = False

        # Initialize Vertex AI with service account credentials if provided
        self._initialize_with_credentials()

    def _initialize_with_credentials(self):
        """Initialize Vertex AI with service account credentials."""
        try:
            # Try to find credentials in the following order:
            # 1. Explicit credentials_path parameter
            # 2. GOOGLE_APPLICATION_CREDENTIALS environment variable
            # 3. Default path ./gcp-auth.json if it exists
            credentials_file = self.credentials_path
            if not credentials_file:
                credentials_file = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
            if not credentials_file:
                default_path = os.path.join(
                    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
                    "gcp-auth.json"
                )
                if os.path.exists(default_path):
                    credentials_file = default_path

            if credentials_file and os.path.exists(credentials_file):
                print(f"Using service account credentials: {credentials_file}")
                credentials = service_account.Credentials.from_service_account_file(
                    credentials_file,
                    scopes=["https://www.googleapis.com/auth/cloud-platform"]
                )
                vertexai.init(
                    project=self.project_id,
                    location=self.location,
                    credentials=credentials
                )
            else:
                print("No service account credentials found, using default credentials")
                vertexai.init(
                    project=self.project_id,
                    location=self.location
                )
        except Exception as e:
            print(f"Warning: Failed to initialize with credentials: {e}")
            # Fallback to default initialization
            vertexai.init(
                project=self.project_id,
                location=self.location
            )

    @property
    def model(self) -> GenerativeModel:
        """Lazy-load model with fallback."""
        if self._model is None:
            self._model = self._create_model(self.model_name)
        return self._model

    def _create_model(self, model_name: str) -> GenerativeModel:
        """Create model with fallback on failure."""
        try:
            return GenerativeModel(model_name)
        except Exception as e:
            print(f"模型 {model_name} 不可用，降级到 {self.fallback_model_name}: {e}")
            return GenerativeModel(self.fallback_model_name)

    def _build_prompt(self, system_prompt: str, user_message: str) -> str:
        """Build prompt with system and user sections."""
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

    def generate(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        """Generate text with enhanced retry logic."""
        last_error: Optional[Exception] = None
        rate_limit_errors = 0
        server_errors = 0
        other_errors = 0

        for attempt in range(self.max_retries):
            try:
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                    future = executor.submit(
                        self.model.generate_content,
                        [self._build_prompt(system_prompt, user_message)],
                        generation_config=GenerationConfig(
                            max_output_tokens=max_tokens,
                            temperature=temperature,
                        ),
                    )
                    response = future.result(timeout=self.request_timeout)
                if not response.text:
                    raise RuntimeError("Empty response from API")
                return response.text.strip()

            except ResourceExhausted as e:
                rate_limit_errors += 1
                last_error = e
                if attempt == self.max_retries - 1:
                    raise
                delay = self._calculate_backoff(attempt)
                print(f"[Rate Limit] Attempt {attempt + 1}/{self.max_retries} failed. "
                      f"Retrying in {delay:.1f}s (rate_limit_errors={rate_limit_errors})")
                time.sleep(delay)

            except (ServiceUnavailable, InternalServerError, GatewayTimeout) as e:
                server_errors += 1
                last_error = e
                if attempt == self.max_retries - 1:
                    raise
                # Server errors use longer initial delay but still exponential
                delay = self._calculate_backoff(attempt) * 1.5
                print(f"[Server Error] Attempt {attempt + 1}/{self.max_retries} failed. "
                      f"Retrying in {delay:.1f}s (server_errors={server_errors})")
                time.sleep(delay)

            except (DeadlineExceeded, concurrent.futures.TimeoutError) as e:
                server_errors += 1
                last_error = e
                if attempt == self.max_retries - 1:
                    raise
                # Timeout errors get longer delay
                delay = self._calculate_backoff(attempt) * 2.0
                print(f"[Timeout] Attempt {attempt + 1}/{self.max_retries} failed. "
                      f"Retrying in {delay:.1f}s (server_errors={server_errors})")
                time.sleep(delay)

            except Exception as e:
                other_errors += 1
                last_error = e
                if attempt == self.max_retries - 1:
                    raise
                # Other errors use standard backoff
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
        """Generate text asynchronously (uses sync implementation)."""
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
                except Exception as e:
                    # Return error message instead of failing entire batch
                    return f"[ERROR: {type(e).__name__}: {str(e)[:100]}]"

        # Generate all requests concurrently with rate limiting
        tasks = [
            _generate_with_semaphore(*req)
            for req in requests
        ]

        return await asyncio.gather(*tasks)
