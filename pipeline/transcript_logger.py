import json
from datetime import UTC, datetime
from pathlib import Path

from providers.openai_provider import sanitize_error_message

_PROJECT_ROOT = Path(__file__).resolve().parent.parent


class TranscriptLogger:
    """Persist provider interaction transcripts for synthetic scenarios."""

    def __init__(self, transcript_directory: str | Path | None = None):
        self.transcript_directory = (
            Path(transcript_directory)
            if transcript_directory is not None
            else _PROJECT_ROOT / "transcripts"
        )
        try:
            self.transcript_directory.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise RuntimeError(
                "Failed to initialize transcript directory "
                f"'{self.transcript_directory}': {error}"
            ) from error

    def log_transcript(
        self,
        *,
        run_id: str,
        scenario_id: str,
        provider: str,
        is_external_llm: bool,
        model: str | None,
        system_prompt: str,
        user_prompt: str,
        provider_response: str | None,
        error: str | None = None,
    ) -> str:
        entry = {
            "run_id": run_id,
            "scenario_id": scenario_id,
            "provider": provider,
            "is_external_llm": is_external_llm,
            "transcript_type": (
                "external_llm_transcript"
                if is_external_llm
                else "mock_provider_transcript"
            ),
            "model": model,
            "timestamp": datetime.now(UTC).isoformat(),
            "synthetic_only": True,
            "system_prompt": sanitize_error_message(system_prompt),
            "user_prompt": sanitize_error_message(user_prompt),
            "provider_response": (
                sanitize_error_message(provider_response)
                if provider_response is not None
                else None
            ),
            "error": sanitize_error_message(error) if error else None,
        }

        transcript_file = self.transcript_directory / f"{run_id}.json"
        try:
            with transcript_file.open("w", encoding="utf-8") as file:
                json.dump(entry, file, indent=4, ensure_ascii=False)
        except OSError as exc:
            raise RuntimeError(
                f"Failed to write transcript file '{transcript_file}': {exc}"
            ) from exc

        return str(transcript_file)
