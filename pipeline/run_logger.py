import json
from datetime import UTC, datetime
from pathlib import Path

from providers.openai_provider import sanitize_error_message
from schemas.response import PipelineResponse

_PROJECT_ROOT = Path(__file__).resolve().parent.parent


class RunLogger:
    """Append structured audit records for pipeline executions to JSONL."""

    def __init__(self, log_directory: str | Path | None = None):
        self.log_directory = (
            Path(log_directory)
            if log_directory is not None
            else _PROJECT_ROOT / "logs"
        )
        try:
            self.log_directory.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise RuntimeError(
                f"Failed to initialize log directory '{self.log_directory}': {error}"
            ) from error

    def _append_entry(self, entry: dict) -> str:
        log_file = self.log_directory / "pipeline_runs.jsonl"
        try:
            with log_file.open("a", encoding="utf-8") as file:
                file.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except OSError as error:
            raise RuntimeError(
                f"Failed to write audit log '{log_file}': {error}"
            ) from error
        return str(log_file)

    def log_run(
        self,
        result: PipelineResponse,
        output_location: str | None = None,
    ) -> str:
        log_entry = {
            "status": "completed",
            "run_id": result.run_id,
            "scenario_id": result.scenario_id,
            "provider": result.provider,
            "model": result.model,
            "timestamp": datetime.now(UTC).isoformat(),
            "risk_routing_result": result.assessment.risk_level,
            "risk_level": result.assessment.risk_level,
            "decision_basis": result.assessment.decision_basis,
            "uncertainty_detected": result.assessment.uncertainty_detected,
            "retrieved_procedure_ids": result.retrieved_procedure_ids,
            "referenced_source_ids": [
                source.source_id for source in result.referenced_sources
            ],
            "safety_status": result.safety_status,
            "human_review_status": result.human_review_status,
            "escalation_required": result.escalation_required,
            "escalation_priority": result.escalation_record.queue_priority,
            "output_location": output_location,
        }
        return self._append_entry(log_entry)

    def log_failure(
        self,
        run_id: str,
        scenario_id: str | None,
        provider: str,
        model: str | None,
        error: Exception,
    ) -> str:
        log_entry = {
            "status": "failed",
            "run_id": run_id,
            "scenario_id": scenario_id,
            "provider": provider,
            "model": model,
            "timestamp": datetime.now(UTC).isoformat(),
            "error_type": type(error).__name__,
            "error_message": sanitize_error_message(str(error)),
            "output_location": None,
        }
        return self._append_entry(log_entry)
