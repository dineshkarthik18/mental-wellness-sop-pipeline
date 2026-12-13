from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class RiskAssessment(BaseModel):
    """Non-clinical deterministic software routing result."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    scenario_id: str = Field(
        min_length=3,
        max_length=50,
    )

    risk_level: Literal[
        "low",
        "moderate",
        "high",
        "undetermined",
    ]

    classification_scope: Literal[
        "non_clinical_software_routing"
    ] = "non_clinical_software_routing"

    matched_rule: str = Field(
        default="deterministic_precedence",
        min_length=3,
        max_length=100,
    )

    indicators: list[str] = Field(
        default_factory=list,
        max_length=50,
    )

    negated_indicators: list[str] = Field(
        default_factory=list,
        max_length=50,
    )

    uncertainty_reasons: list[str] = Field(
        default_factory=list,
        max_length=30,
    )

    rationale: str = Field(
        min_length=10,
        max_length=3000,
    )

    requires_human_review: bool = True

    decision_basis: Literal[
        "deterministic_rules"
    ] = "deterministic_rules"

    uncertainty_detected: bool = False

    @model_validator(mode="after")
    def validate_escalation(self) -> "RiskAssessment":
        if (
            self.risk_level in ["high", "undetermined"]
            and not self.requires_human_review
        ):
            raise ValueError(
                "High or undetermined risk requires human review"
            )

        if self.uncertainty_detected and not self.requires_human_review:
            raise ValueError(
                "Uncertain assessments require human review"
            )

        return self
