from knowledge_base.procedure_loader import ProcedureLoader
from knowledge_base.source_loader import SourceLoader
from pipeline.orchestrator import CrisisResponsePipeline
from providers.mock_provider import MockProvider


def test_high_risk_case_fails_closed():
    sources = SourceLoader().load_sources()
    procedures = ProcedureLoader().load_procedures(sources)

    pipeline = CrisisResponsePipeline(
        provider=MockProvider(),
        procedures=procedures,
        sources=sources,
    )

    scenario = {
        "scenario_id": "HIGH-TEST-001",
        "scenario_text": (
            "A synthetic college scenario involving reported immediate danger."
        ),
        "setting": "college",
        "immediate_danger": "yes",
        "synthetic": True,
    }

    result = pipeline.run(scenario)

    assert result.assessment.risk_level == "high"
    assert result.safety_status == "failed"
    assert result.escalation_required is True
    assert result.escalation_record.queue_priority == "urgent"
    assert result.escalation_record.missing_procedures is True
    assert result.escalation_record.safety_status == "failed"
    assert result.human_review_status == "pending"
    assert result.retrieved_procedure_ids == []
    assert result.referenced_sources == []
    assert any(
        "No applicable SOP procedure" in warning
        for warning in result.warnings
    )
