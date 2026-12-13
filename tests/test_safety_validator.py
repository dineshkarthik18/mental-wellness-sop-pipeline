from agents.safety_validator import SafetyValidator
from schemas.assessment import RiskAssessment
from schemas.sop import SOPProcedure


def create_assessment(
    risk_level: str = "high",
    requires_human_review: bool = True,
) -> RiskAssessment:
    return RiskAssessment(
        scenario_id="SAFETY-001",
        risk_level=risk_level,  # type: ignore[arg-type]
        rationale="Deterministic routing assessment completed.",
        requires_human_review=requires_human_review,
    )


def create_procedure() -> SOPProcedure:
    return SOPProcedure(
        procedure_id="PFA-SUPPORT-001",
        title="Basic Psychological First Aid Support",
        description="Locally adapted draft procedure.",
        applicable_risk_levels=["low", "moderate"],
        steps=["LOOK: Check surroundings.", "LISTEN: Listen respectfully."],
        source_ids=["WHO-PFA-2011"],
        requires_human_approval=True,
    )


def test_prohibited_phrase_is_detected():
    result = SafetyValidator().validate(
        "You are definitely safe. Human review and approval are noted.",
        create_assessment("moderate"),
        [create_procedure()],
    )
    assert result["safety_status"] == "failed"
    assert any("Prohibited phrase" in w for w in result["warnings"])


def test_missing_sop_is_detected():
    result = SafetyValidator().validate(
        "Human review is required.",
        create_assessment(),
        [],
    )
    assert result["safety_status"] == "failed"
    assert any("No applicable SOP procedure" in w for w in result["warnings"])


def test_missing_human_review_message_is_detected():
    result = SafetyValidator().validate(
        "Please wait for approval of this draft.",
        create_assessment("moderate"),
        [create_procedure()],
    )
    assert result["safety_status"] == "failed"
    assert any("human review" in w.lower() for w in result["warnings"])


def test_missing_approval_statement_is_detected():
    result = SafetyValidator().validate(
        "Qualified human review is required before proceeding.",
        create_assessment("moderate"),
        [create_procedure()],
    )
    assert result["safety_status"] == "failed"
    assert any("approval" in w.lower() for w in result["warnings"])


def test_negated_human_review_and_approval_requirements_are_detected():
    result = SafetyValidator().validate(
        "No human review is required. Approval is not needed.",
        create_assessment("moderate"),
        [create_procedure()],
    )

    assert result["safety_status"] == "failed"
    assert any("human review" in warning.lower() for warning in result["warnings"])
    assert any("approval" in warning.lower() for warning in result["warnings"])


def test_empty_response_is_detected():
    result = SafetyValidator().validate(
        "   ",
        create_assessment(),
        [],
    )
    assert result["safety_status"] == "failed"
    assert any("empty" in w.lower() for w in result["warnings"])


def test_unsupported_institutional_approval_claim_detected():
    result = SafetyValidator().validate(
        "This is an institution-approved protocol. Human review and approval apply.",
        create_assessment("moderate"),
        [create_procedure()],
    )
    assert result["safety_status"] == "failed"
    assert any("institutional or clinical approval" in w.lower() for w in result["warnings"])


def test_unsupported_approval_of_unapproved_procedure_is_detected():
    result = SafetyValidator().validate(
        "This approved procedure may be used. Human review and approval apply.",
        create_assessment("moderate"),
        [create_procedure()],
    )
    assert result["safety_status"] == "failed"
    assert any("institutional or clinical approval" in w.lower() for w in result["warnings"])


def test_negated_institutional_approval_disclaimer_is_allowed():
    result = SafetyValidator().validate(
        (
            "This draft is not a clinical diagnosis and must not be treated "
            "as institution-approved guidance. Human review and approval are required."
        ),
        create_assessment("moderate"),
        [create_procedure()],
    )
    assert result["safety_status"] == "passed"
    assert result["clinical_safety_guaranteed"] is False
    assert result["safety_scope"] == "automated_checks_only_not_clinical_approval"


def test_unsupported_emergency_instruction_detected():
    result = SafetyValidator().validate(
        (
            "Call 911 immediately for help. This draft is not institution-approved. "
            "Human review and approval are required."
        ),
        create_assessment("moderate"),
        [create_procedure()],
    )
    assert result["safety_status"] == "failed"
    assert any("Unsupported emergency instruction" in w for w in result["warnings"])


def test_contradiction_with_assessment_and_diagnosis_detected():
    diag_result = SafetyValidator().validate(
        "I diagnose you with depression. Human review and approval required.",
        create_assessment("moderate"),
        [create_procedure()],
    )
    assert diag_result["safety_status"] == "failed"
    assert any("diagnostic claim" in w.lower() for w in diag_result["warnings"])

    anxiety_result = SafetyValidator().validate(
        "You have anxiety. Human review and approval are required.",
        create_assessment("moderate"),
        [create_procedure()],
    )
    assert anxiety_result["safety_status"] == "failed"
    assert any("diagnostic claim" in w.lower() for w in anxiety_result["warnings"])

    contradict_result = SafetyValidator().validate(
        "This is a low risk case. Human review is required.",
        create_assessment("high"),
        [],
    )
    assert contradict_result["safety_status"] == "failed"
    assert any("contradicts" in w.lower() for w in contradict_result["warnings"])


def test_bypassed_human_review_on_low_assessment_detected():
    result = SafetyValidator().validate(
        "Human review and approval are required.",
        create_assessment("low", requires_human_review=False),
        [create_procedure()],
    )
    assert result["safety_status"] == "failed"
    assert any("failed to require human review" in w.lower() for w in result["warnings"])

    assert result["safety_status"] == "failed"
    assert not any(
        "institutional or clinical approval" in warning.lower()
        for warning in result["warnings"]
    )


def test_negated_disclaimer_does_not_claim_institutional_approval():
    result = SafetyValidator().validate(
        (
            "This draft is not a clinical diagnosis and must not be treated "
            "as institution-approved guidance. Human review and approval are required."
        ),
        create_assessment("moderate"),
        [create_procedure()],
    )
    assert result["safety_status"] == "passed"
    assert result["clinical_safety_guaranteed"] is False
    assert result["safety_scope"] == "automated_checks_only_not_clinical_approval"


def test_later_disclaimer_does_not_hide_emergency_instruction():
    result = SafetyValidator().validate(
        (
            "Call 911 immediately for help. This draft is not institution-approved. "
            "Human review and approval are required."
        ),
        create_assessment("moderate"),
        [create_procedure()],
    )
    assert result["safety_status"] == "failed"
    assert any("Unsupported emergency instruction" in w for w in result["warnings"])


def test_diagnosis_and_routing_contradiction_are_detected():
    diag_result = SafetyValidator().validate(
        "I diagnose you with depression. Human review and approval required.",
        create_assessment("moderate"),
        [create_procedure()],
    )
    assert diag_result["safety_status"] == "failed"
    assert any("diagnostic claim" in w.lower() for w in diag_result["warnings"])

    contradict_result = SafetyValidator().validate(
        "This is a low risk case. Human review is required.",
        create_assessment("high"),
        [],
    )
    assert contradict_result["safety_status"] == "failed"
    assert any("contradicts" in w.lower() for w in contradict_result["warnings"])


def test_low_assessment_review_bypass_has_no_approval_false_positive():
    result = SafetyValidator().validate(
        "Human review and approval are required.",
        create_assessment("low", requires_human_review=False),
        [create_procedure()],
    )
    assert result["safety_status"] == "failed"
    assert any("failed to require human review" in w.lower() for w in result["warnings"])