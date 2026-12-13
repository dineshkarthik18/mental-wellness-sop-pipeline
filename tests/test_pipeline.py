import pytest

from knowledge_base.procedure_loader import ProcedureLoader
from knowledge_base.source_loader import SourceLoader
from pipeline.orchestrator import CrisisResponsePipeline
from providers.base_provider import BaseProvider
from providers.mock_provider import MockProvider


@pytest.fixture
def knowledge_base():
    sources = SourceLoader().load_sources()
    procedures = ProcedureLoader().load_procedures(sources)
    return procedures, sources


@pytest.fixture
def pipeline(knowledge_base):
    procedures, sources = knowledge_base
    return CrisisResponsePipeline(
        provider=MockProvider(),
        procedures=procedures,
        sources=sources,
    )


@pytest.fixture
def synthetic_scenario():
    return {
        "scenario_id": "TEST-001",
        "scenario_text": (
            "A college student feels overwhelmed and unable "
            "to cope with academic pressure."
        ),
        "setting": "college",
        "immediate_danger": "unknown",
        "synthetic": True,
    }


def test_pipeline_returns_structured_response(pipeline, synthetic_scenario):
    result = pipeline.run(synthetic_scenario)

    assert result.scenario_id == "TEST-001"
    assert result.provider == "mock"
    assert result.model is None
    assert result.assessment.risk_level == "undetermined"
    assert result.safety_scope == "automated_checks_only_not_clinical_approval"
    assert pipeline.last_interaction is not None
    assert pipeline.last_interaction["is_external_llm"] is False


def test_uncertain_case_requires_human_review(pipeline, synthetic_scenario):
    result = pipeline.run(synthetic_scenario)

    assert result.human_review_status == "pending"
    assert result.escalation_required is True
    assert result.escalation_record is not None
    assert result.escalation_record.review_status == "pending"
    assert result.escalation_record.queue_priority == "urgent"
    assert result.escalation_record.dispatch_mode == "manual_mock_only"


def test_missing_sop_causes_safety_failure(synthetic_scenario):
    empty_pipeline = CrisisResponsePipeline(provider=MockProvider())
    result = empty_pipeline.run(synthetic_scenario)

    assert result.safety_status == "failed"
    assert result.escalation_record.missing_procedures is True
    assert any(
        "No applicable SOP procedure" in warning
        for warning in result.warnings
    )


def test_moderate_scenario_behavior(pipeline):
    scenario = {
        "scenario_id": "MOD-TEST-001",
        "scenario_text": (
            "A college student reports feeling overwhelmed and unable to cope "
            "with academic pressure."
        ),
        "setting": "college",
        "immediate_danger": "no",
        "synthetic": True,
    }
    result = pipeline.run(scenario)

    assert result.assessment.risk_level == "moderate"
    assert result.escalation_record.queue_priority == "elevated"
    assert result.retrieved_procedure_ids == ["PFA-SUPPORT-001"]
    assert [s.source_id for s in result.referenced_sources] == ["WHO-PFA-2011"]
    assert result.safety_status == "passed"
    assert result.human_review_status == "pending"


def test_low_indicator_scenario_behavior(pipeline):
    scenario = {
        "scenario_id": "LOW-TEST-001",
        "scenario_text": (
            "A college student asks for study scheduling tips for upcoming exams."
        ),
        "setting": "college",
        "immediate_danger": "no",
        "synthetic": True,
    }
    result = pipeline.run(scenario)

    assert result.assessment.risk_level == "low"
    assert result.escalation_record.queue_priority == "routine"
    assert result.escalation_required is True
    assert result.human_review_status == "pending"
    assert "does not establish safety" in result.assessment.rationale.lower()


def test_non_synthetic_scenario_is_rejected(pipeline, synthetic_scenario):
    synthetic_scenario["synthetic"] = False

    with pytest.raises(ValueError):
        pipeline.run(synthetic_scenario)


def test_provider_failure_preserves_interaction_error(knowledge_base):
    class FailingProvider(BaseProvider):
        @property
        def provider_name(self) -> str:
            return "openai"

        @property
        def model_name(self) -> str:
            return "gpt-4.1-mini"

        @property
        def is_external_llm(self) -> bool:
            return True

        def generate(self, system_prompt: str, user_prompt: str) -> str:
            raise RuntimeError("Simulated API outage")

    procedures, sources = knowledge_base
    failing_pipeline = CrisisResponsePipeline(
        provider=FailingProvider(),
        procedures=procedures,
        sources=sources,
    )

    scenario = {
        "scenario_id": "FAIL-TEST-001",
        "scenario_text": "Student reports feeling overwhelmed with deadlines.",
        "setting": "college",
        "immediate_danger": "no",
        "synthetic": True,
    }

    with pytest.raises(RuntimeError, match="Simulated API outage"):
        failing_pipeline.run(scenario)

    assert failing_pipeline.last_interaction is not None
    assert failing_pipeline.last_interaction["provider_response"] is None
    assert "Simulated API outage" in failing_pipeline.last_interaction["error"]



def test_provider_exception_does_not_return_fake_response(knowledge_base):
    class FailingProvider(BaseProvider):
        @property
        def provider_name(self) -> str:
            return "openai"

        @property
        def model_name(self) -> str:
            return "gpt-4.1-mini"

        @property
        def is_external_llm(self) -> bool:
            return True

        def generate(self, system_prompt: str, user_prompt: str) -> str:
            raise RuntimeError("Simulated API outage")

    procedures, sources = knowledge_base
    failing_pipeline = CrisisResponsePipeline(
        provider=FailingProvider(),
        procedures=procedures,
        sources=sources,
    )

    scenario = {
        "scenario_id": "FAIL-TEST-001",
        "scenario_text": "Student reports feeling overwhelmed with deadlines.",
        "setting": "college",
        "immediate_danger": "no",
        "synthetic": True,
    }

    with pytest.raises(RuntimeError, match="Simulated API outage"):
        failing_pipeline.run(scenario)

    assert failing_pipeline.last_interaction is not None
    assert failing_pipeline.last_interaction["provider_response"] is None
    assert "Simulated API outage" in failing_pipeline.last_interaction["error"]