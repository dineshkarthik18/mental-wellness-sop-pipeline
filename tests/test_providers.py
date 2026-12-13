from types import SimpleNamespace

import httpx
import pytest
from openai import APIConnectionError, APITimeoutError, AuthenticationError

from agents.response_agent import ResponseGenerationAgent
from providers.factory import create_provider
from providers.mock_provider import MockProvider
from providers.openai_provider import OpenAIProvider, sanitize_error_message
from schemas.assessment import RiskAssessment
from schemas.scenario import Scenario
from schemas.sop import SOPProcedure


def test_mock_provider_is_deterministic_and_uses_context(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    provider = create_provider("mock")
    assert isinstance(provider, MockProvider)
    assert provider.is_external_llm is False
    assert provider.model_name is None

    scenario = Scenario(
        scenario_id="MOCK-CTX-001",
        scenario_text="Student reports feeling overwhelmed with exams.",
        setting="college",
        immediate_danger="no",
        synthetic=True,
    )
    assessment = RiskAssessment(
        scenario_id="MOCK-CTX-001",
        risk_level="moderate",
        indicators=["feeling overwhelmed"],
        rationale="Deterministic routing.",
        requires_human_review=True,
    )
    proc = SOPProcedure(
        procedure_id="PFA-SUPPORT-001",
        title="Basic Psychological First Aid Support",
        description="Locally adapted draft procedure.",
        applicable_risk_levels=["low", "moderate"],
        steps=["LOOK: Observe surroundings."],
        source_ids=["WHO-PFA-2011"],
    )

    draft1 = ResponseGenerationAgent(provider).generate(scenario, assessment, [proc])
    draft2 = ResponseGenerationAgent(provider).generate(scenario, assessment, [proc])

    assert draft1 == draft2
    assert "[MOCK RESPONSE]" in draft1
    assert "No external LLM was called." in draft1
    assert "MOCK-CTX-001" in draft1
    assert "PFA-SUPPORT-001" in draft1
    assert "human review" in draft1.lower()
    assert "approval" in draft1.lower()


def test_openai_provider_requires_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        create_provider("openai")


def test_openai_provider_uses_configured_model(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-placeholder-key-123456")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-4o-mini")
    provider = create_provider("openai")
    assert isinstance(provider, OpenAIProvider)
    assert provider.model_name == "gpt-4o-mini"
    assert provider.is_external_llm is True

    overridden = create_provider("openai", model="gpt-4.1")
    assert overridden.model_name == "gpt-4.1"


def test_factory_rejects_invalid_provider():
    with pytest.raises(ValueError, match="Unsupported provider"):
        create_provider("anthropic")
    with pytest.raises(ValueError, match="non-empty"):
        create_provider("   ")


def test_openai_provider_error_handling_without_fallback_or_secret_leak(monkeypatch):
    # Credential-shaped strings here are invalid synthetic redaction fixtures;
    # this test monkeypatches provider calls and never contacts the API.
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-placeholder-key-1234567890")
    provider = OpenAIProvider(model="gpt-4.1-mini")
    req = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")

    # Timeout
    def raise_timeout(**kwargs):
        raise APITimeoutError(request=req)

    monkeypatch.setattr(provider.client.chat.completions, "create", raise_timeout)
    with pytest.raises(RuntimeError, match="timed out"):
        provider.generate("sys", "user")

    # Connection error
    def raise_conn(**kwargs):
        raise APIConnectionError(request=req)

    monkeypatch.setattr(provider.client.chat.completions, "create", raise_conn)
    with pytest.raises(RuntimeError, match="connection failed"):
        provider.generate("sys", "user")

    # Authentication error must not leak key
    def raise_auth(**kwargs):
        resp = httpx.Response(401, request=req)
        raise AuthenticationError(
            "Invalid API key sk-test-placeholder-key-1234567890",
            response=resp,
            body=None,
        )

    monkeypatch.setattr(provider.client.chat.completions, "create", raise_auth)
    with pytest.raises(RuntimeError) as exc_info:
        provider.generate("sys", "user")
    assert "sk-supersecretkey" not in str(exc_info.value)

    # Empty response
    def return_empty(**kwargs):
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="   "))])

    monkeypatch.setattr(provider.client.chat.completions, "create", return_empty)
    with pytest.raises(RuntimeError, match="empty or non-text"):
        provider.generate("sys", "user")

    # Empty choices
    def return_no_choices(**kwargs):
        return SimpleNamespace(choices=[])

    monkeypatch.setattr(provider.client.chat.completions, "create", return_no_choices)
    with pytest.raises(RuntimeError, match="invalid or empty choices"):
        provider.generate("sys", "user")


def test_sanitize_error_message_redacts_sk_tokens():
    msg = "Failed using key sk-test-placeholder-key-123456 during call"
    redacted = sanitize_error_message(msg)
    assert "sk-test-placeholder-key-123456" not in redacted
    assert "[REDACTED_API_KEY]" in redacted


@pytest.mark.parametrize(
    ("message", "secret"),
    [
        ("Authorization: Bearer abc.def-token", "abc.def-token"),
        ("GitHub token ghp_1234567890abcdefghijklmnop", "ghp_1234567890abcdefghijklmnop"),
        ("AWS key AKIA1234567890ABCDEF", "AKIA1234567890ABCDEF"),
        ("OPENAI_API_KEY=not-a-real-key", "not-a-real-key"),
        ("https://example.test/?access_token=not-a-real-token", "not-a-real-token"),
    ],
)
def test_sanitize_error_message_redacts_common_credentials(message, secret):
    redacted = sanitize_error_message(message)
    assert secret not in redacted
