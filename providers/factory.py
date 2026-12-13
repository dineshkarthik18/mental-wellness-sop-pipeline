import os

from providers.base_provider import BaseProvider
from providers.mock_provider import MockProvider
from providers.openai_provider import OpenAIProvider


def create_provider(
    provider_name: str,
    model: str | None = None,
) -> BaseProvider:
    """Create the configured response-drafting provider."""
    if not isinstance(provider_name, str) or not provider_name.strip():
        raise ValueError("Provider name must be a non-empty string ('mock' or 'openai').")

    normalized = provider_name.lower().strip()

    if normalized == "mock":
        return MockProvider()

    if normalized == "openai":
        selected_model = (
            model.strip()
            if isinstance(model, str) and model.strip()
            else os.getenv("OPENAI_MODEL", "gpt-4.1-mini").strip()
        )
        return OpenAIProvider(model=selected_model)

    raise ValueError(
        f"Unsupported provider: {provider_name}. Choose 'mock' or 'openai'."
    )
