import json
from datetime import date

import pytest

from agents.sop_retrieval_agent import SOPRetrievalAgent
from knowledge_base.procedure_loader import ProcedureLoader
from knowledge_base.source_loader import SourceLoader
from schemas.assessment import RiskAssessment
from schemas.sop import SOPProcedure, SOPSource


def test_sources_load_successfully():
    sources = SourceLoader().load_sources()

    assert len(sources) >= 1
    who_source = next(s for s in sources if s.source_id == "WHO-PFA-2011")
    assert who_source.source_type == "official_external_reference"
    assert who_source.verification_status == "verified"
    assert who_source.publication_date == date(2011, 10, 2)
    assert who_source.page == "18 (printed page)"
    assert who_source.unverified_fields == []

    act_source = next(s for s in sources if s.source_id == "INDIA-MHA-2017")
    assert act_source.verification_status == "unverified"
    assert (
        str(act_source.url)
        == "https://upload.indiacode.nic.in/showfile?actid=AC_CEN_12_13_00024_201710_1517807327874&filename=a2017-10.pdf&type=actfile"
    )
    assert set(act_source.unverified_fields) == {
        "official_title",
        "issuing_organization",
        "publication_date",
        "provision",
        "page",
        "url_content",
    }

    telemanas_source = next(s for s in sources if s.source_id == "INDIA-TELEMANAS")
    assert telemanas_source.verification_status == "partially_verified"
    assert "helpline_numbers_and_operating_hours" in telemanas_source.unverified_fields


def test_procedures_load_with_valid_sources():
    sources = SourceLoader().load_sources()
    procedures = ProcedureLoader().load_procedures(sources)

    assert len(procedures) >= 1
    pfa = next(p for p in procedures if p.procedure_id == "PFA-SUPPORT-001")
    assert pfa.procedure_origin == "locally_adapted_draft"
    assert pfa.approval_status == "draft_unapproved"
    assert pfa.requires_human_approval is True


def test_duplicate_source_ids_rejected(tmp_path):
    source_data = [
        {
            "source_id": "DUP-SRC",
            "title": "Source One",
            "issuing_organization": "Org",
            "jurisdiction": "India",
            "url": "https://example.org/1",
        },
        {
            "source_id": "DUP-SRC",
            "title": "Source Two",
            "issuing_organization": "Org",
            "jurisdiction": "India",
            "url": "https://example.org/2",
        },
    ]
    src_file = tmp_path / "sources.json"
    src_file.write_text(json.dumps(source_data), encoding="utf-8")

    with pytest.raises(ValueError, match="Duplicate source ID"):
        SourceLoader(source_file=src_file).load_sources()


def test_duplicate_and_unknown_source_procedures_rejected(tmp_path):
    sources = SourceLoader().load_sources()

    proc_unknown = {
        "procedure_id": "BAD-PROC-001",
        "title": "Invalid Source Procedure",
        "description": "References a non-existent source ID.",
        "applicable_risk_levels": ["low"],
        "steps": ["Step 1"],
        "source_ids": ["NON-EXISTENT-SOURCE"],
        "requires_human_approval": True,
    }
    (tmp_path / "bad.json").write_text(json.dumps(proc_unknown), encoding="utf-8")

    with pytest.raises(ValueError, match="Unknown source IDs"):
        ProcedureLoader(procedure_directory=tmp_path).load_procedures(sources)


def test_duplicate_procedure_ids_rejected(tmp_path):
    sources = SourceLoader().load_sources()
    proc = {
        "procedure_id": "DUP-PROC-001",
        "title": "Duplicate Procedure",
        "description": "Locally adapted draft procedure.",
        "applicable_risk_levels": ["low"],
        "steps": ["Step 1"],
        "source_ids": ["WHO-PFA-2011"],
        "requires_human_approval": True,
    }
    (tmp_path / "a.json").write_text(json.dumps(proc), encoding="utf-8")
    (tmp_path / "b.json").write_text(json.dumps(proc), encoding="utf-8")

    with pytest.raises(ValueError, match="Duplicate procedure ID"):
        ProcedureLoader(procedure_directory=tmp_path).load_procedures(sources)


def test_who_pfa_rejected_for_high_risk_mapping(tmp_path):
    sources = SourceLoader().load_sources()
    bad_pfa = {
        "procedure_id": "BAD-PFA-HIGH",
        "title": "Misapplied PFA",
        "description": "Improperly maps WHO PFA to high risk.",
        "applicable_risk_levels": ["high"],
        "steps": ["Step 1"],
        "source_ids": ["WHO-PFA-2011"],
        "requires_human_approval": True,
    }
    (tmp_path / "bad_pfa.json").write_text(json.dumps(bad_pfa), encoding="utf-8")

    with pytest.raises(ValueError, match="WHO-PFA-2011"):
        ProcedureLoader(procedure_directory=tmp_path).load_procedures(sources)


def test_moderate_risk_retrieves_pfa_procedure():
    sources = SourceLoader().load_sources()
    procedures = ProcedureLoader().load_procedures(sources)

    assessment = RiskAssessment(
        scenario_id="TEST-KB-001",
        risk_level="moderate",
        rationale="Moderate distress indicators identified.",
        requires_human_review=True,
    )

    matched_procedures, matched_sources = SOPRetrievalAgent().retrieve(
        assessment, procedures, sources
    )

    assert any(p.procedure_id == "PFA-SUPPORT-001" for p in matched_procedures)
    assert any(s.source_id == "WHO-PFA-2011" for s in matched_sources)


def test_high_risk_does_not_retrieve_moderate_only_sop():
    sources = SourceLoader().load_sources()
    procedures = ProcedureLoader().load_procedures(sources)

    assessment = RiskAssessment(
        scenario_id="TEST-KB-002",
        risk_level="high",
        rationale="High risk requires urgent human review.",
        requires_human_review=True,
    )

    matched_procedures, matched_sources = SOPRetrievalAgent().retrieve(
        assessment, procedures, sources
    )

    assert matched_procedures == []
    assert matched_sources == []


def test_retrieval_agent_rejects_unknown_source_directly():
    source = SOPSource(
        source_id="KNOWN-SRC",
        title="Known Source",
        issuing_organization="Org",
        jurisdiction="India",
        url="https://example.org",
    )
    proc = SOPProcedure(
        procedure_id="PROC-BAD",
        title="Bad Procedure",
        description="Cites unknown source directly.",
        applicable_risk_levels=["low"],
        steps=["Step 1"],
        source_ids=["UNKNOWN-SRC"],
    )
    assessment = RiskAssessment(
        scenario_id="TEST-KB-003",
        risk_level="low",
        rationale="No indicators matched.",
        requires_human_review=True,
    )

    with pytest.raises(ValueError, match="unknown sources"):
        SOPRetrievalAgent().retrieve(assessment, [proc], [source])


def test_unverified_source_is_rejected_by_loader_and_retrieval(tmp_path):
    unverified_source = SOPSource(
        source_id="UNVERIFIED-SRC",
        title="Unverified Reference",
        issuing_organization="Unknown Org",
        jurisdiction="Unknown",
        url="https://example.org",
        verification_status="unverified",
        unverified_fields=["title", "issuing_organization", "url"],
    )
    proc_dict = {
        "procedure_id": "PROC-UNVERIFIED",
        "title": "Procedure Using Unverified Source",
        "description": "Should be rejected because source is unverified.",
        "applicable_risk_levels": ["low"],
        "steps": ["Step 1"],
        "source_ids": ["UNVERIFIED-SRC"],
        "requires_human_approval": True,
    }
    (tmp_path / "proc_unverified.json").write_text(
        json.dumps(proc_dict), encoding="utf-8"
    )

    with pytest.raises(ValueError, match="unverified sources"):
        ProcedureLoader(procedure_directory=tmp_path).load_procedures(
            [unverified_source]
        )

    proc = SOPProcedure.model_validate(proc_dict)
    assessment = RiskAssessment(
        scenario_id="TEST-KB-004",
        risk_level="low",
        rationale="No indicators matched.",
        requires_human_review=True,
    )
    with pytest.raises(ValueError, match="unverified sources"):
        SOPRetrievalAgent().retrieve(assessment, [proc], [unverified_source])
