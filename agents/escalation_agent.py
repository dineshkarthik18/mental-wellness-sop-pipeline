from datetime import UTC, datetime
from uuid import uuid4

from schemas.assessment import RiskAssessment
from schemas.escalation import EscalationRecord


class EscalationAgent:
    """Create manual human-review queue records without automated dispatch."""

    def create_escalation_record(
        self,
        assessment: RiskAssessment,
        warnings: list[str] | None = None,
        safety_status: str = "requires_review",
        missing_procedures: bool = False,
    ) -> EscalationRecord:
        warnings = list(warnings or [])

        # Software queue priority only, never a clinical severity classification.
        if assessment.risk_level in ["high", "undetermined"]:
            queue_priority = "urgent"
        elif assessment.risk_level == "moderate":
            queue_priority = "elevated"
        else:
            queue_priority = "routine"

        return EscalationRecord(
            escalation_id=str(uuid4()),
            scenario_id=assessment.scenario_id,
            risk_level=assessment.risk_level,
            queue_priority=queue_priority,
            priority_scope="software_queue_priority_not_clinical",
            review_required=True,
            review_status="pending",
            reason=assessment.rationale,
            missing_procedures=missing_procedures,
            safety_status=safety_status,
            safety_warnings=warnings,
            created_at=datetime.now(UTC),
            dispatch_mode="manual_mock_only",
        )
