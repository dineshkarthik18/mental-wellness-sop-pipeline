# Mental Wellness Crisis Response SOP Pipeline

A modular, human-in-the-loop Python pipeline for processing **synthetic** mental-wellness scenarios through deterministic routing, source-tracked draft retrieval, response drafting, automated safety checks, human-review escalation queueing, and structured audit logging.

> **Non-Clinical Disclaimer:** This repository is an academic demonstration and assessment prototype. It is **not** a clinical diagnostic system, suicide-risk assessment tool, emergency dispatch service, or production-ready crisis platform. Every scenario requires qualified human review, and no real-world emergency dispatch is performed.

## Purpose and Problem Statement

Mental-wellness intake workflows often involve sensitive, ambiguous text where an unconstrained LLM could hallucinate clinical diagnoses, fabricate emergency phone numbers, or claim institutional authority. This pipeline demonstrates a constrained software architecture that:

- Separates **deterministic routing** from **LLM response drafting**.
- Restricts SOP retrieval to **explicitly tracked draft procedures** tied to documented external sources.
- **Fails closed** when applicable procedures or source references are missing.
- Requires **qualified human review** for every processed scenario.

## Architecture

The pipeline executes eight separated stages:

```text
Synthetic Scenario JSON
        |
        v
1. Intake Validation (IntakeAgent)
        |
        v
2. Deterministic Risk-Indicator Routing (RiskAssessmentAgent)
        |
        v
3. SOP Retrieval & Source Integrity Check (SOPRetrievalAgent)
        |
        v
4. Response Drafting (ResponseGenerationAgent via Mock or OpenAI Provider)
        |
        v
5. Automated Safety Validation (SafetyValidator)
        |
        v
6. Human-Review Escalation Queueing (EscalationAgent)
        |
        v
7. Output Persistence (OutputWriter -> outputs/<run_id>.json)
        |
        v
8. Audit & Transcript Logging (RunLogger -> logs/pipeline_runs.jsonl,
                               TranscriptLogger -> transcripts/<run_id>.json)
```

## Agent Responsibilities

| Component | Module | Responsibility |
|---|---|---|
| `IntakeAgent` | `agents/intake_agent.py` | Validates strict Pydantic schema, rejects extra fields and unsafe IDs, enforces `synthetic: true`. |
| `RiskAssessmentAgent` | `agents/risk_agent.py` | Applies explicit 5-step deterministic precedence over normalized text, clause-scoped negation, and uncertainty cues. Outputs a non-clinical software routing label. |
| `SOPRetrievalAgent` | `agents/sop_retrieval_agent.py` | Validates source/procedure uniqueness and references, filters procedures strictly by routed category, and blocks misuse of WHO PFA for high/undetermined risk. |
| `ResponseGenerationAgent` | `agents/response_agent.py` | Builds constrained system/user prompts and invokes the configured provider (`mock` or `openai`) for draft generation only. |
| `SafetyValidator` | `agents/safety_validator.py` | Runs deterministic rule checks (empty output, prohibited phrases, missing SOPs, missing or waived human review/approval requirements, unsupported institutional approval or emergency instructions, contradictions). |
| `EscalationAgent` | `agents/escalation_agent.py` | Creates a manual-only (`manual_mock_only`) human-review escalation record with status `pending` and software queue priority (`urgent`, `elevated`, or `routine`). |

## Technology Stack

| Component | Package / Version |
|---|---|
| Language | Python 3.13 |
| Schema Validation | Pydantic (`>=2.10,<3.0`) |
| CLI | Typer (`>=0.15,<1.0`) |
| Terminal Formatting | Rich (`>=13.9,<15.0`) |
| LLM SDK | OpenAI Python SDK (`>=1.68,<3.0`) |
| Environment Loading | python-dotenv (`>=1.0,<2.0`) |
| Testing | pytest (`>=8.0,<10.0`) |

## Repository Structure

```text
mental-wellness-sop-pipeline/
├── agents/
│   ├── intake_agent.py
│   ├── risk_agent.py
│   ├── sop_retrieval_agent.py
│   ├── response_agent.py
│   ├── safety_validator.py
│   └── escalation_agent.py
├── providers/
│   ├── base_provider.py
│   ├── factory.py
│   ├── mock_provider.py
│   └── openai_provider.py
├── pipeline/
│   ├── orchestrator.py
│   ├── output_writer.py
│   ├── run_logger.py
│   └── transcript_logger.py
├── schemas/
│   ├── scenario.py
│   ├── assessment.py
│   ├── sop.py
│   ├── escalation.py
│   └── response.py
├── knowledge_base/
│   ├── source_loader.py
│   ├── procedure_loader.py
│   ├── sources/sources.json
│   └── procedures/pfa_support.json
├── cli/
│   └── main.py
├── test_scenarios/
│   ├── demo_scenario.json
│   ├── moderate_scenario.json
│   ├── negation_scenario.json
│   └── high_risk_scenario.json
├── tests/
│   ├── test_schemas_and_intake.py
│   ├── test_risk_agent.py
│   ├── test_knowledge_base.py
│   ├── test_providers.py
│   ├── test_safety_validator.py
│   ├── test_pipeline.py
│   ├── test_high_risk_pipeline.py
│   └── test_logging_and_cli.py
├── docs/
│   ├── operator_manual.md
│   ├── developer_manual.md
│   ├── design_decisions.md
│   ├── source_verification_report.md
│   ├── FINAL_ASSESSMENT_COMPLIANCE_REPORT.md
│   ├── TECHNICAL_AUDIT_REPORT.md
│   └── PRIVACY_AND_SECURITY_REPORT.md
├── outputs/
├── logs/
├── transcripts/
├── .env.example
├── .gitignore
├── pytest.ini
├── requirements.txt
└── README.md
```

## Installation

From the project directory in PowerShell (Python 3.13 required):

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Environment Configuration

The default `mock` provider runs completely offline without any API key or `.env` file.

To use the optional `openai` response-drafting provider, copy `.env.example` to `.env`, edit it locally, and replace the placeholder with your own API key. Never paste the key into a command, source file, issue, or transcript:

```powershell
Copy-Item .env.example .env
notepad .env
```

The CLI loads `.env` without overriding variables already set in the process environment. The supported settings are:

| Variable | Purpose | Default |
|---|---|---|
| `OPENAI_API_KEY` | Required only for `--provider openai`; keep it local and secret. | None |
| `OPENAI_MODEL` | Default model when `--model` is not supplied. | `gpt-4.1-mini` |
| `OPENAI_TIMEOUT_SECONDS` | OpenAI request timeout in seconds. | `30.0` |
| `OPENAI_MAX_RETRIES` | OpenAI SDK retry limit. | `2` |

The key is never required for tests or mock runs. Never commit `.env` or real API credentials. Never use real patient, student, or personally identifiable data. Live provider requests send the scenario-derived prompt to the configured external provider; use synthetic data only.

## Exact CLI Commands

Commands below assume the project directory is the current PowerShell directory.

Display CLI help:

```powershell
.\.venv\Scripts\python.exe -m cli.main --help
```

Run a synthetic scenario with the offline deterministic mock provider:

```powershell
.\.venv\Scripts\python.exe -m cli.main test_scenarios/moderate_scenario.json --provider mock
```

Run all included synthetic demo scenarios in mock mode:

```powershell
.\.venv\Scripts\python.exe -m cli.main test_scenarios/demo_scenario.json --provider mock
.\.venv\Scripts\python.exe -m cli.main test_scenarios/moderate_scenario.json --provider mock
.\.venv\Scripts\python.exe -m cli.main test_scenarios/negation_scenario.json --provider mock
.\.venv\Scripts\python.exe -m cli.main test_scenarios/high_risk_scenario.json --provider mock
```

Run with the OpenAI provider (requires `OPENAI_API_KEY` in environment or `.env`):

```powershell
.\.venv\Scripts\python.exe -m cli.main test_scenarios/moderate_scenario.json --provider openai --model gpt-4.1-mini
```

Optional directory overrides for isolated runs:

```powershell
.\.venv\Scripts\python.exe -m cli.main test_scenarios/moderate_scenario.json --provider mock --output-dir outputs --log-dir logs --transcript-dir transcripts
```

## Example Execution

Running `.\.venv\Scripts\python.exe -m cli.main test_scenarios/high_risk_scenario.json --provider mock`:

- Routes `DEMO-004` via `precedence_1_declared_immediate_danger` to `risk_level: "high"` (`non_clinical_software_routing`).
- Retrieves no procedures (`retrieved_procedure_ids: []`, `referenced_sources: []`), because only a low/moderate Psychological First Aid draft (`PFA-SUPPORT-001`) exists in `knowledge_base/procedures/`.
- Fails closed in `SafetyValidator` (`safety_status: "failed"`, warning: `"No applicable SOP procedure was retrieved."`).
- Creates a pending `EscalationRecord` with `queue_priority: "urgent"`, `review_required: true`, and `dispatch_mode: "manual_mock_only"`.

## Testing Instructions

Run the complete automated pytest suite (all external API calls are mocked; no API key is required):

```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pip check
```

If Ruff is installed separately, run the full-project lint check:

```powershell
ruff check .
```

Ruff is a development tool and is not a runtime dependency in `requirements.txt`.

## Outputs, Audit Logs, and Transcripts

- `outputs/<run_id>.json`: Full structured `PipelineResponse` JSON containing routing, draft response, referenced sources, safety check status, warnings, and escalation record.
- `logs/pipeline_runs.jsonl`: Append-only JSON Lines audit trail recording run metadata, routing outcome, procedure/source IDs, safety state, manual-review status, and sanitized failures. Failed runs do not log unvalidated scenario IDs.
- `transcripts/<run_id>.json`: Provider interaction transcript containing synthetic prompts/responses, `provider`, `is_external_llm`, `transcript_type`, `model`, and `timestamp`. Common credential formats are redacted on a best-effort basis. These files can still contain the supplied scenario text; use synthetic data only and do not add real personal data or secrets.
- Private AI-assisted development exports and raw session logs are intentionally excluded from this public submission.

## Human-Review Requirements

- Every scenario requires qualified human review (`human_review_status: "pending"`).
- Escalation records remain `pending` until a human explicitly approves or rejects them outside this prototype.
- `high` and `undetermined` routing categories receive `urgent` queue priority; `moderate` receives `elevated`; `low` receives `routine`.
- Automated safety checks (`safety_status: "passed"`) indicate only that configured rule checks passed; they never certify clinical safety or institutional approval.

## Limitations

- Deterministic phrase routing cannot capture full linguistic nuance, metaphor, sarcasm, or non-English inputs, and has both false-positive (unnegated quoted phrases) and false-negative (unlisted indirect expressions) limitations.
- Only one locally adapted draft procedure (`PFA-SUPPORT-001`, low/moderate only) is present; high and undetermined scenarios intentionally fail closed for human review.
- Source metadata is not uniformly verified. The WHO PFA reference is verified only for its narrow “look, listen, link” use. The Mental Healthcare Act, 2017, Section 115 remains unverified: the official India Code record/PDF could not be inspected, and the accessible e-Gazette routes did not expose the Act. Tele MANAS remains partially verified. See [the source verification report](docs/source_verification_report.md).
- The prototype is not clinically validated and must not be used for live crisis intervention.
- Credential redaction is best-effort for common token formats; it is not a general personal-data scrubber. Never supply real personal information or secrets.

## Documentation

- [Operator Manual](docs/operator_manual.md)
- [Developer Manual](docs/developer_manual.md)
- [Design Decisions](docs/design_decisions.md)
- [Source Verification Report](docs/source_verification_report.md)
- [Final Assessment Compliance Report](docs/FINAL_ASSESSMENT_COMPLIANCE_REPORT.md)
- [Technical Audit Report](docs/TECHNICAL_AUDIT_REPORT.md)
- [Privacy and Security Report](docs/PRIVACY_AND_SECURITY_REPORT.md)
