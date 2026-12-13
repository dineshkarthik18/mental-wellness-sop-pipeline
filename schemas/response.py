from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from schemas.assessment import RiskAssessment
from schemas.escalation import EscalationRecord
from schemas.sop import SOPSource


class PipelineResponse(BaseModel):
    """Structured output returned by a completed pipeline run."""

    model_config = ConfigDict(extra="forbid")

    run_id: str = Field(min_length=3, max_length=100)

    scenario_id: str = Field(min_length=3, max_length=50)

    provider: Literal["mock", "openai"]

    model: str | None = None

    assessment: RiskAssessment

    retrieved_procedure_ids: list[str] = Field(
        default_factory=list
    )

    generated_response: str = Field(
        min_length=1,
        max_length=10000,
    )

    referenced_sources: list[SOPSource] = Field(
        default_factory=list
    )

    safety_status: Literal[
        "passed",
        "failed",
        "requires_review",
    ]

    safety_scope: Literal[
        "automated_checks_only_not_clinical_approval"
    ] = "automated_checks_only_not_clinical_approval"

    human_review_status: Literal[
        "pending",
        "approved",
        "rejected",
    ] = "pending"

    escalation_required: Literal[True] = True

    escalation_record: EscalationRecord

    warnings: list[str] = Field(
        default_factory=list
    )

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC)
    )
