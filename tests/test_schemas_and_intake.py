import pytest
from pydantic import ValidationError

from agents.intake_agent import IntakeAgent
from schemas.assessment import RiskAssessment
from schemas.scenario import Scenario
from schemas.sop import SOPProcedure, SOPSource


def test_valid_synthetic_scenario_passes_intake():
    data = {
        "scenario_id": "INTAKE-001",
        "scenario_text": "Synthetic scenario describing academic stress.",
        "setting": "college",
        "immediate_danger": "no",
        "synthetic": True,
    }
    scenario = IntakeAgent().process(data)
    assert isinstance(scenario, Scenario)
    assert scenario.scenario_id == "INTAKE-001"


def test_non_synthetic_scenario_rejected():
    data = {
        "scenario_id": "INTAKE-002",
        "scenario_text": "Scenario with synthetic set to false.",
        "setting": "college",
        "immediate_danger": "no",
        "synthetic": False,
    }
    with pytest.raises(ValueError, match="synthetic"):
        IntakeAgent().process(data)


def test_missing_synthetic_flag_rejected():
    data = {
        "scenario_id": "INTAKE-003",
        "scenario_text": "Scenario omitting synthetic flag.",
        "setting": "college",
        "immediate_danger": "no",
    }
    with pytest.raises(ValueError, match="synthetic"):
        IntakeAgent().process(data)


def test_extra_fields_forbidden_on_scenario():
    data = {
        "scenario_id": "INTAKE-004",
        "scenario_text": "Synthetic scenario with unexpected PII field.",
        "setting": "college",
        "immediate_danger": "no",
        "synthetic": True,
        "student_name": "Should Not Be Allowed",
    }
    with pytest.raises(ValidationError):
        IntakeAgent().process(data)


def test_invalid_scenario_id_and_non_dict_rejected():
    with pytest.raises(TypeError):
        IntakeAgent().process(["not", "a", "dict"])  # type: ignore[arg-type]

    with pytest.raises(ValidationError):
        IntakeAgent().process(
            {
                "scenario_id": "../bad/id",
                "scenario_text": "Synthetic scenario with unsafe id.",
                "synthetic": True,
            }
        )


def test_risk_assessment_enforces_human_review_for_high_and_uncertain():
    with pytest.raises(ValidationError):
        RiskAssessment(
            scenario_id="ASSESS-001",
            risk_level="high",
            rationale="High-risk indicator detected.",
            requires_human_review=False,
        )

    with pytest.raises(ValidationError):
        RiskAssessment(
            scenario_id="ASSESS-002",
            risk_level="moderate",
            rationale="Uncertain assessment.",
            requires_human_review=False,
            uncertainty_detected=True,
        )


def test_sop_schemas_reject_blank_or_duplicate_fields():
    with pytest.raises(ValidationError):
        SOPSource(
            source_id="   ",
            title="Valid Title",
            issuing_organization="Org",
            jurisdiction="India",
            url="https://example.org",
        )

    with pytest.raises(ValidationError):
        SOPProcedure(
            procedure_id="PROC-001",
            title="Draft Support Procedure",
            description="Locally adapted draft procedure.",
            applicable_risk_levels=["low", "low"],
            steps=["Step 1"],
            source_ids=["WHO-PFA-2011"],
        )

    with pytest.raises(ValidationError):
        SOPProcedure(
            procedure_id="PROC-002",
            title="Draft Support Procedure",
            description="Locally adapted draft procedure.",
            applicable_risk_levels=["low"],
            steps=["Step 1"],
            source_ids=["SRC-1", "SRC-1"],
        )

    with pytest.raises(ValidationError):
        SOPProcedure(
            procedure_id="PROC-003",
            title="Draft Support Procedure",
            description="Locally adapted draft procedure.",
            applicable_risk_levels=["low"],
            steps=["Step 1"],
            source_ids=["WHO-PFA-2011"],
            requires_human_approval=False,
        )
