"""Base AI Provider abstract class."""
from abc import ABC, abstractmethod


class AIProvider(ABC):
    """Abstract AI Provider interface."""

    @abstractmethod
    def generate(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        """Generate text response.

        Args:
            system_prompt: System prompt for the AI
            user_message: User message
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature

        Returns:
            Generated text response
        """
        pass

    @abstractmethod
    async def generate_async(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        """Generate text response asynchronously.

        Args:
            system_prompt: System prompt for the AI
            user_message: User message
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature

        Returns:
            Generated text response
        """
        pass
