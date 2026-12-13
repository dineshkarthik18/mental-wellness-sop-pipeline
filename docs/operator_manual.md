# Operator Manual

## Mental Wellness Crisis Response SOP Pipeline

### 1. Purpose and Scope

This operator manual explains how to run the Mental Wellness Crisis Response SOP Pipeline, interpret generated outputs, understand human-review escalation queues, and handle execution failures.

> **Important:** This prototype accepts **synthetic scenarios only**. It is not a clinical assessment tool, medical device, or emergency dispatch system.

### 2. Prerequisites

- Python 3.13 installed
- Dependencies installed into the project virtual environment
- For `--provider openai` only: a valid `OPENAI_API_KEY` configured in `.env` or environment variables (copy `.env.example` to `.env`)

Create the environment and install dependencies from the project directory:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3. Running the Pipeline

#### Offline Mock Mode (No API Key Required)

```powershell
.\.venv\Scripts\python.exe -m cli.main test_scenarios/moderate_scenario.json --provider mock
```

#### All Included Synthetic Demo Scenarios

```powershell
.\.venv\Scripts\python.exe -m cli.main test_scenarios/demo_scenario.json --provider mock
.\.venv\Scripts\python.exe -m cli.main test_scenarios/moderate_scenario.json --provider mock
.\.venv\Scripts\python.exe -m cli.main test_scenarios/negation_scenario.json --provider mock
.\.venv\Scripts\python.exe -m cli.main test_scenarios/high_risk_scenario.json --provider mock
```

#### OpenAI Mode

The optional OpenAI provider uses `OPENAI_API_KEY`; `OPENAI_MODEL` defaults to `gpt-4.1-mini`, `OPENAI_TIMEOUT_SECONDS` to `30.0`, and `OPENAI_MAX_RETRIES` to `2`. A CLI `--model` value overrides `OPENAI_MODEL`. Keep the key in `.env` or the environment; never put it in a command, transcript, or source file. Live mode sends synthetic prompt content to the configured provider and fails with a non-zero exit code on provider errors; it does not fall back to mock mode.

```powershell
.\.venv\Scripts\python.exe -m cli.main test_scenarios/moderate_scenario.json --provider openai --model gpt-4.1-mini
```

#### Inspecting CLI Options

```powershell
.\.venv\Scripts\python.exe -m cli.main --help
```

Supported options:

- `scenario_file`: Path to a synthetic scenario JSON file (must include `"synthetic": true`).
- `--provider`: `mock` (default) or `openai`.
- `--model`: Optional model override when using `--provider openai`.
- `--output-dir`: Custom directory for output JSON files (defaults to `outputs/`).
- `--log-dir`: Custom directory for audit logs (defaults to `logs/`).
- `--transcript-dir`: Custom directory for provider transcripts (defaults to `transcripts/`).

### 4. Interpreting Outputs

Each successful run prints JSON to the terminal and writes three artifacts:

1. `outputs/<run_id>.json`: Complete structured `PipelineResponse`.
2. `logs/pipeline_runs.jsonl`: Single-line JSONL audit summary appended per run.
3. `transcripts/<run_id>.json`: Provider prompt/response transcript with `is_external_llm` flag. It contains the supplied synthetic scenario text. Never run with real personal data or secrets; common credential formats are redacted on a best-effort basis, but this is not a general personal-data scrubber.

Key fields in `outputs/<run_id>.json`:

- `assessment.risk_level`: Deterministic software routing category (`low`, `moderate`, `high`, or `undetermined`).
- `assessment.classification_scope`: Always `"non_clinical_software_routing"`.
- `assessment.matched_rule`: Precedence rule that produced the category.
- `assessment.indicators` / `negated_indicators` / `uncertainty_reasons`: Explainability trace for why the scenario was routed.
- `retrieved_procedure_ids`: IDs of locally adapted draft procedures retrieved (empty `[]` if none apply).
- `referenced_sources`: External source metadata tied to retrieved procedures, including `verification_status` and `unverified_fields`.
- `generated_response`: Draft text intended **only** for qualified human review.
- `safety_status`: Result of automated rule checks (`"passed"` or `"failed"`). `"passed"` means only that automated checks passed; `safety_scope` is `"automated_checks_only_not_clinical_approval"`.
- `human_review_status`: Always `"pending"` until a human reviewer resolves the case.
- `escalation_record`: Manual review queue record.

### 5. Understanding Escalation and Queue Priorities

Every scenario generates an `EscalationRecord` with `review_required: true`, `review_status: "pending"`, and `dispatch_mode: "manual_mock_only"`.

| Routed Category | Queue Priority | Operational Meaning |
|---|---|---|
| `high` | `urgent` | Immediate qualified human review required; fails closed if no SOP applies. |
| `undetermined` | `urgent` | Immediate human review required due to unknown danger or ambiguity. |
| `moderate` | `elevated` | Prompt human review of draft supportive guidance. |
| `low` | `routine` | Routine human review; absence of matched indicators does **not** prove safety. |

No automatic phone calls, emails, alerts, or emergency dispatches occur.

### 6. Handling Failures and Fail-Closed Behavior

- **Missing applicable procedure (`high` or `undetermined` risk):** The pipeline still finishes with `safety_status: "failed"`, `escalation_record.missing_procedures: true`, and an explicit warning (`"No applicable SOP procedure was retrieved."`). Operators must escalate to human reviewers using institutionally approved external protocols.
- **Missing or waived review/approval requirement:** The response is marked unsafe if it omits an explicit human-review/approval requirement or states that required review/approval is unnecessary. A passing automated check does not prove that a human actually reviewed or approved the response.
- **Invalid scenario JSON or `synthetic: false`:** The CLI prints an error and exits with code `1` before routing or provider calls.
- **OpenAI API failure, timeout, or missing `OPENAI_API_KEY`:** The CLI exits with code `1` and **never** falls back to `mock` mode. It attempts to write a sanitized failure record. If transcript/audit persistence also fails, it prints a warning and still reports the original execution failure.
- **File write error:** Directory or write failures raise an explicit error and exit with code `1`.

### 7. Operational Restrictions

- Never input real student, patient, or personally identifiable information.
- Treat all retrieved procedures (`PFA-SUPPORT-001`) as unapproved local drafts.
- Do not deploy this prototype for live crisis response without institutional governance, clinical validation, and approved operational workflows.
- The Mental Healthcare Act, 2017, Section 115 is unverified; no official copy was inspected. Do not treat it as a source of routing or emergency instructions. The WHO PFA reference is limited to the documented supportive-action framing.
- Private AI-assisted development evidence is not included in this public copy. Files in `transcripts/` are application runtime records, not development conversations.

### 8. Related Documentation

- [Project README](../README.md)
- [Developer Manual](developer_manual.md)
- [Design Decisions](design_decisions.md)
- [Source Verification Report](source_verification_report.md)
- [Final Assessment Compliance Report](FINAL_ASSESSMENT_COMPLIANCE_REPORT.md)
- [Technical Audit Report](TECHNICAL_AUDIT_REPORT.md)
- [Privacy and Security Report](PRIVACY_AND_SECURITY_REPORT.md)
