from abc import ABC, abstractmethod


class BaseProvider(ABC):
    """Abstract base class for response-drafting providers."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Identifier for the provider (e.g., 'mock' or 'openai')."""

    @property
    def model_name(self) -> str | None:
        """Configured model identifier if an external LLM is used."""
        return None

    @property
    def is_external_llm(self) -> bool:
        """Whether this provider calls an external LLM service."""
        return False

    @abstractmethod
    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        """Generate a response draft from the supplied prompts."""

    def health_check(self) -> bool:
        return True
