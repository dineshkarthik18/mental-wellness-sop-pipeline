import os
import re

from openai import (
    APIConnectionError,
    APIError,
    APITimeoutError,
    AuthenticationError,
    OpenAI,
)

from providers.base_provider import BaseProvider

_SECRET_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"sk-[A-Za-z0-9_-]{8,}"), "[REDACTED_API_KEY]"),
    (
        re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9_]{12,}|github_pat_[A-Za-z0-9_]{12,})\b"),
        "[REDACTED_TOKEN]",
    ),
    (re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"), "[REDACTED_TOKEN]"),
    (re.compile(r"\bBearer\s+[A-Za-z0-9._~+/-]+=*", re.IGNORECASE), "Bearer [REDACTED_TOKEN]"),
    (
        re.compile(
            r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\."
            r"[A-Za-z0-9_-]{10,}\b"
        ),
        "[REDACTED_TOKEN]",
    ),
    (
        re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
        "[REDACTED_TOKEN]",
    ),
    (
        re.compile(
            r"\b(?:OPENAI_API_KEY|API[_-]?KEY|ACCESS[_-]?TOKEN|AUTH[_-]?TOKEN|"
            r"REFRESH[_-]?TOKEN|CLIENT[_-]?SECRET|SECRET(?:[_-]?KEY)?|PASSWORD|"
            r"AWS[_-]?(?:ACCESS[_-]?KEY|SECRET[_-]?ACCESS[_-]?KEY|SESSION[_-]?TOKEN))"
            r"\b(\s*[:=]\s*)[^\s,;]+",
            re.IGNORECASE,
        ),
        r"\1[REDACTED_SECRET]",
    ),
    (
        re.compile(
            r"([?&](?:access_token|auth|api_key|token|key)=)[^&\s#]+",
            re.IGNORECASE,
        ),
        r"\1[REDACTED_SECRET]",
    ),
    (
        re.compile(
            r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?"
            r"-----END [A-Z ]*PRIVATE KEY-----"
        ),
        "[REDACTED_PRIVATE_KEY]",
    ),
)


def sanitize_error_message(message: str) -> str:
    """Redact common credential formats from text persisted to logs."""
    for pattern, replacement in _SECRET_PATTERNS:
        message = pattern.sub(replacement, message)
    return message


class OpenAIProvider(BaseProvider):
    """OpenAI chat-completions provider for response drafting only."""

    def __init__(
        self,
        model: str = "gpt-4.1-mini",
        timeout: float | None = None,
        max_retries: int | None = None,
    ):
        api_key = (os.getenv("OPENAI_API_KEY") or "").strip()
        if not api_key:
            raise ValueError(
                "OPENAI_API_KEY is missing. Configure it in your environment."
            )

        if not model or not model.strip():
            raise ValueError("OpenAI model name cannot be empty.")

        resolved_timeout = (
            timeout
            if timeout is not None
            else float(os.getenv("OPENAI_TIMEOUT_SECONDS", "30.0"))
        )
        resolved_retries = (
            max_retries
            if max_retries is not None
            else int(os.getenv("OPENAI_MAX_RETRIES", "2"))
        )

        self.model = model.strip()
        self.timeout = resolved_timeout
        self.max_retries = resolved_retries

        self.client = OpenAI(
            api_key=api_key,
            timeout=self.timeout,
            max_retries=self.max_retries,
        )

    @property
    def provider_name(self) -> str:
        return "openai"

    @property
    def model_name(self) -> str:
        return self.model

    @property
    def is_external_llm(self) -> bool:
        return True

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0,
            )
        except APITimeoutError as error:
            raise RuntimeError(
                "OpenAI provider timed out while generating a draft."
            ) from error
        except AuthenticationError as error:
            raise RuntimeError(
                "OpenAI authentication failed. Check OPENAI_API_KEY."
            ) from error
        except APIConnectionError as error:
            raise RuntimeError(
                "OpenAI connection failed. Check network access and endpoint."
            ) from error
        except APIError as error:
            safe_detail = sanitize_error_message(type(error).__name__)
            raise RuntimeError(
                f"OpenAI API error ({safe_detail})."
            ) from error
        except Exception as error:
            safe_detail = sanitize_error_message(type(error).__name__)
            raise RuntimeError(
                f"OpenAI provider failed ({safe_detail})."
            ) from error

        choices = getattr(completion, "choices", None)
        if not choices or not isinstance(choices, list):
            raise RuntimeError("OpenAI returned an invalid or empty choices list.")

        message = getattr(choices[0], "message", None)
        content = getattr(message, "content", None)

        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("OpenAI returned an empty or non-text response.")

        return content.strip()

    def health_check(self) -> bool:
        return bool((os.getenv("OPENAI_API_KEY") or "").strip())
