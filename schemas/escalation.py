from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class EscalationRecord(BaseModel):
    """Manual human-review queue record (no automated real-world dispatch)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    escalation_id: str

    scenario_id: str

    risk_level: Literal[
        "low",
        "moderate",
        "high",
        "undetermined",
    ]

    queue_priority: Literal[
        "routine",
        "elevated",
        "urgent",
    ]

    priority_scope: Literal[
        "software_queue_priority_not_clinical"
    ] = "software_queue_priority_not_clinical"

    review_required: Literal[True] = True

    review_status: Literal[
        "pending",
        "approved",
        "rejected",
    ] = "pending"

    reason: str

    missing_procedures: bool = False

    safety_status: Literal[
        "passed",
        "failed",
        "requires_review",
    ] = "requires_review"

    safety_warnings: list[str] = Field(
        default_factory=list
    )

    created_at: datetime

    dispatch_mode: Literal[
        "manual_mock_only"
    ] = "manual_mock_only"
