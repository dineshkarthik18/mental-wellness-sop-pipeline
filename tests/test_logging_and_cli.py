import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from cli.main import app
from knowledge_base.procedure_loader import ProcedureLoader
from knowledge_base.source_loader import SourceLoader
from pipeline.orchestrator import CrisisResponsePipeline
from pipeline.output_writer import OutputWriter
from pipeline.run_logger import RunLogger
from pipeline.transcript_logger import TranscriptLogger
from providers.mock_provider import MockProvider


def _run_sample_result():
    sources = SourceLoader().load_sources()
    procedures = ProcedureLoader().load_procedures(sources)
    pipeline = CrisisResponsePipeline(
        provider=MockProvider(),
        procedures=procedures,
        sources=sources,
    )
    scenario = {
        "scenario_id": "LOG-TEST-001",
        "scenario_text": "Student reports feeling overwhelmed with exams.",
        "setting": "college",
        "immediate_danger": "no",
        "synthetic": True,
    }
    return pipeline, pipeline.run(scenario)


def test_output_writer_and_run_logger_record_all_required_fields(tmp_path):
    _, result = _run_sample_result()
    out_dir = tmp_path / "outputs"
    log_dir = tmp_path / "logs"

    output_path = OutputWriter(output_directory=out_dir).save(result)
    assert Path(output_path).is_file()
    saved = json.loads(Path(output_path).read_text(encoding="utf-8"))
    assert saved["run_id"] == result.run_id

    log_path = RunLogger(log_directory=log_dir).log_run(
        result, output_location=output_path
    )
    lines = Path(log_path).read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    entry = json.loads(lines[0])

    for key in [
        "run_id",
        "scenario_id",
        "provider",
        "model",
        "timestamp",
        "risk_routing_result",
        "retrieved_procedure_ids",
        "referenced_source_ids",
        "safety_status",
        "human_review_status",
        "escalation_priority",
        "output_location",
    ]:
        assert key in entry

    assert entry["run_id"] == result.run_id
    assert entry["risk_routing_result"] == "moderate"
    assert entry["retrieved_procedure_ids"] == ["PFA-SUPPORT-001"]
    assert entry["referenced_source_ids"] == ["WHO-PFA-2011"]
    assert entry["escalation_priority"] == "elevated"
    assert entry["output_location"] == output_path


# Credential-shaped strings in this test are invalid synthetic redaction fixtures.
def test_transcript_logger_distinguishes_mock_and_llm_and_redacts(tmp_path):
    pipeline, _ = _run_sample_result()
    t_dir = tmp_path / "transcripts"
    logger = TranscriptLogger(transcript_directory=t_dir)

    mock_path = logger.log_transcript(**pipeline.last_interaction)
    mock_data = json.loads(Path(mock_path).read_text(encoding="utf-8"))
    assert mock_data["is_external_llm"] is False
    assert mock_data["transcript_type"] == "mock_provider_transcript"
    assert mock_data["provider"] == "mock"
    assert mock_data["model"] is None
    assert mock_data["synthetic_only"] is True
    assert "system_prompt" in mock_data
    assert "user_prompt" in mock_data
    assert "[MOCK RESPONSE]" in mock_data["provider_response"]

    llm_path = logger.log_transcript(
        run_id="llm-run-123",
        scenario_id="LOG-TEST-001",
        provider="openai",
        is_external_llm=True,
        model="gpt-4.1-mini",
        system_prompt="sys",
        user_prompt="usr",
        provider_response=None,
        error="Auth failed for sk-test-placeholder-error-123456",
    )
    llm_data = json.loads(Path(llm_path).read_text(encoding="utf-8"))
    assert llm_data["is_external_llm"] is True
    assert llm_data["transcript_type"] == "external_llm_transcript"
    assert llm_data["model"] == "gpt-4.1-mini"
    assert "sk-test-placeholder-error" not in llm_data["error"]
    assert "[REDACTED_API_KEY]" in llm_data["error"]

    secret_prompt_path = logger.log_transcript(
        run_id="secret-run-123",
        scenario_id="LOG-TEST-001",
        provider="openai",
        is_external_llm=True,
        model="gpt-4.1-mini",
        system_prompt="Key: sk-test-placeholder-system-123456",
        user_prompt=(
            "Synthetic input with sk-test-placeholder-user-123456 "
            "and Authorization: Bearer synthetic-placeholder-token"
        ),
        provider_response="Echoed sk-test-placeholder-response-123456",
    )
    secret_prompt = json.loads(Path(secret_prompt_path).read_text(encoding="utf-8"))
    assert "sk-test-placeholder-system" not in secret_prompt["system_prompt"]
    assert "sk-test-placeholder-user" not in secret_prompt["user_prompt"]
    assert "synthetic-placeholder-token" not in secret_prompt["user_prompt"]
    assert "sk-test-placeholder-response" not in secret_prompt["provider_response"]


def test_output_and_transcript_write_failures_raise_clearly(tmp_path):
    _, result = _run_sample_result()
    blocking_file = tmp_path / "not_a_dir"
    blocking_file.write_text("occupied", encoding="utf-8")

    with pytest.raises(RuntimeError, match="Failed to initialize output directory"):
        OutputWriter(output_directory=blocking_file).save(result)

    with pytest.raises(RuntimeError, match="Failed to initialize transcript directory"):
        TranscriptLogger(transcript_directory=blocking_file)


def test_cli_help_and_mock_execution(tmp_path):
    runner = CliRunner()

    help_res = runner.invoke(app, ["--help"])
    assert help_res.exit_code == 0
    assert "Scenario file" in help_res.output or "scenario_file" in help_res.output

    out_dir = tmp_path / "outputs"
    log_dir = tmp_path / "logs"
    t_dir = tmp_path / "transcripts"

    run_res = runner.invoke(
        app,
        [
            "test_scenarios/moderate_scenario.json",
            "--provider",
            "mock",
            "--output-dir",
            str(out_dir),
            "--log-dir",
            str(log_dir),
            "--transcript-dir",
            str(t_dir),
        ],
    )
    assert run_res.exit_code == 0
    assert len(list(out_dir.glob("*.json"))) == 1
    assert (log_dir / "pipeline_runs.jsonl").is_file()
    assert len(list(t_dir.glob("*.json"))) == 1


def test_cli_rejects_invalid_inputs_and_missing_api_key(tmp_path, monkeypatch):
    runner = CliRunner()
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    # Missing file
    missing = runner.invoke(
        app,
        [
            str(tmp_path / "does_not_exist.json"),
            "--output-dir",
            str(tmp_path / "out"),
            "--log-dir",
            str(tmp_path / "log"),
            "--transcript-dir",
            str(tmp_path / "tr"),
        ],
    )
    assert missing.exit_code != 0

    # Malformed JSON
    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{invalid json", encoding="utf-8")
    malformed = runner.invoke(
        app,
        [
            str(bad_json),
            "--output-dir",
            str(tmp_path / "out"),
            "--log-dir",
            str(tmp_path / "log"),
            "--transcript-dir",
            str(tmp_path / "tr"),
        ],
    )
    assert malformed.exit_code != 0

    non_object_json = tmp_path / "non_object.json"
    non_object_json.write_text("[]", encoding="utf-8")
    non_object = runner.invoke(
        app,
        [
            str(non_object_json),
            "--output-dir",
            str(tmp_path / "out"),
            "--log-dir",
            str(tmp_path / "log"),
            "--transcript-dir",
            str(tmp_path / "tr"),
        ],
    )
    assert non_object.exit_code != 0

    # Unsupported provider
    bad_prov = runner.invoke(
        app,
        [
            "test_scenarios/moderate_scenario.json",
            "--provider",
            "invalid",
            "--output-dir",
            str(tmp_path / "out"),
            "--log-dir",
            str(tmp_path / "log"),
            "--transcript-dir",
            str(tmp_path / "tr"),
        ],
    )
    assert bad_prov.exit_code != 0

    # OpenAI without API key must fail cleanly (no fallback to mock)
    no_key = runner.invoke(
        app,
        [
            "test_scenarios/moderate_scenario.json",
            "--provider",
            "openai",
            "--output-dir",
            str(tmp_path / "out"),
            "--log-dir",
            str(tmp_path / "log"),
            "--transcript-dir",
            str(tmp_path / "tr"),
        ],
    )
    assert no_key.exit_code != 0


def test_cli_does_not_log_unvalidated_scenario_id(tmp_path):
    scenario = tmp_path / "non_synthetic.json"
    scenario.write_text(
        json.dumps(
            {
                "scenario_id": "person.name",
                "scenario_text": "Synthetic test scenario for an invalid payload.",
                "synthetic": False,
            }
        ),
        encoding="utf-8",
    )
    log_dir = tmp_path / "logs"
    result = CliRunner().invoke(
        app,
        [
            str(scenario),
            "--provider",
            "mock",
            "--log-dir",
            str(log_dir),
            "--output-dir",
            str(tmp_path / "outputs"),
            "--transcript-dir",
            str(tmp_path / "transcripts"),
        ],
    )

    assert result.exit_code == 1
    entry = json.loads((log_dir / "pipeline_runs.jsonl").read_text(encoding="utf-8"))
    assert entry["scenario_id"] is None


def test_cli_runs_from_different_working_directory(tmp_path):
    project_root = Path(__file__).resolve().parent.parent
    scenario = project_root / "test_scenarios" / "moderate_scenario.json"
    out_dir = tmp_path / "outputs"
    log_dir = tmp_path / "logs"
    t_dir = tmp_path / "transcripts"

    env = os.environ.copy()
    env["PYTHONPATH"] = str(project_root)

    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "cli.main",
            str(scenario),
            "--provider",
            "mock",
            "--output-dir",
            str(out_dir),
            "--log-dir",
            str(log_dir),
            "--transcript-dir",
            str(t_dir),
        ],
        cwd=str(tmp_path),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert len(list(out_dir.glob("*.json"))) == 1
    assert (log_dir / "pipeline_runs.jsonl").is_file()
    assert len(list(t_dir.glob("*.json"))) == 1
