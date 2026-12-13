# Developer Manual

## Architecture

`CrisisResponsePipeline` in `pipeline/orchestrator.py` coordinates intake validation, deterministic routing, source-aware procedure retrieval, provider drafting, automated safety checks, and manual escalation-record creation. The CLI in `cli/main.py` loads source/procedure metadata and persists successful outputs, audit records, and provider transcripts.

```text
Scenario JSON -> IntakeAgent -> RiskAssessmentAgent -> SOPRetrievalAgent
              -> ResponseGenerationAgent -> SafetyValidator
              -> EscalationAgent -> PipelineResponse
              -> OutputWriter / RunLogger / TranscriptLogger
```

The pipeline has no real notification or dispatch integration. The escalation record is a local/manual queue record only.

## Schemas (`schemas/`)

Pydantic v2 models use `extra="forbid"` at input and output boundaries:

- `Scenario` (`schemas/scenario.py`) requires `synthetic: true`, constrains the ID to a safe character set, limits text length, and constrains setting/danger fields. The flag validates the declared format; it cannot detect a caller falsely labeling real data synthetic.
- `RiskAssessment` (`schemas/assessment.py`) carries deterministic routing scope, rule, indicators, negations, uncertainty, rationale, and mandatory-review state. High/undetermined and uncertain assessments cannot bypass review.
- `SOPSource` (`schemas/sop.py`) carries source identity, citation metadata, status, unresolved fields, and verification notes.
- `SOPProcedure` is fixed to `procedure_origin="locally_adapted_draft"`, `approval_status="draft_unapproved"`, and `requires_human_approval=true`. Risk categories and source IDs are validated; duplicate IDs/levels are rejected.
- `EscalationRecord` (`schemas/escalation.py`) is fixed to required review and `dispatch_mode="manual_mock_only"`.
- `PipelineResponse` (`schemas/response.py`) represents a completed run and defaults human review to `pending`.

## Agents (`agents/`)

- `IntakeAgent` rejects non-object payloads and anything without `synthetic: true`, then validates the `Scenario`.
- `RiskAssessmentAgent` normalizes case, whitespace, and common Unicode quotes, scans all configured phrase occurrences, scopes negation to punctuation and supported subject-led coordinating clauses, considers uncertainty cues, and applies explicit precedence. It is not a clinical risk assessment or full natural-language understanding system.
- `SOPRetrievalAgent` rejects duplicate/unknown/unverified references and applies explicit category restrictions. Partially verified source metadata may be loaded but remains visibly partial; the current local PFA procedure cites only the verified WHO source and is still unapproved. Mental Healthcare Act, 2017, Section 115 remains unverified because the official document and wording were not inspected.
- `ResponseGenerationAgent` sends only the validated synthetic scenario, routing result, and retrieved draft procedures to the configured response provider.
- `SafetyValidator` performs deterministic phrase/rule checks for selected risks. When review or procedure approval is required, it looks for an explicit affirmative requirement and rejects direct waiver language. These patterns cannot prove a response clinically safe or understand all paraphrases.
- `EscalationAgent` creates a pending manual record with software queue priority (`high`/`undetermined` → `urgent`, `moderate` → `elevated`, `low` → `routine`).

## Providers (`providers/`)

- `BaseProvider` defines the response-drafting interface.
- `MockProvider` parses the prompt context and returns deterministic text. It makes no external LLM call and requires no credentials.
- `OpenAIProvider` uses the OpenAI chat-completions client only for response drafting. It requires `OPENAI_API_KEY`, supports `OPENAI_MODEL`, `OPENAI_TIMEOUT_SECONDS`, and `OPENAI_MAX_RETRIES`, and raises explicit errors for timeout, authentication, connection, API, and malformed-response cases. It never silently falls back to mock.
- `create_provider()` accepts only `mock` and `openai`.

No live OpenAI request was made during this final review. Provider error paths were tested with mocked clients.

## Knowledge base (`knowledge_base/`)

- `SourceLoader` validates the non-empty source JSON list and rejects duplicate source IDs.
- `ProcedureLoader` parses all procedure JSON, checks source references and duplicate IDs, rejects sources marked `unverified`, and prevents WHO-PFA-only procedures from being mapped to `high`/`undetermined`.
- `SOPRetrievalAgent` repeats key reference checks when retrieving.
- Review `docs/source_verification_report.md` before adding or relying on any source. A source citation is not institutional approval for a local procedure.

To add a procedure, first obtain governance approval outside this demonstration, verify each primary source and exact citation, retain `draft_unapproved` until the institution formally approves the procedure, and add tests for loading, retrieval scope, output claims, and escalation behavior. Do not extend risk applicability based on WHO PFA alone.

## Persistence, privacy, and errors

- `OutputWriter` writes structured responses to `outputs/<run_id>.json`.
- `RunLogger` appends summary/failure JSON records to `logs/pipeline_runs.jsonl`. Failure records omit unvalidated scenario IDs and redact common credential formats before persistence.
- `TranscriptLogger` writes provider type and prompt/response data to `transcripts/<run_id>.json`; it applies the same best-effort credential redaction. Prompts contain scenario text. This is not a general PII scrubber: the pipeline is synthetic-only by contract, and callers must not supply personal data or secrets.
- Output, log, transcript, source, and procedure defaults resolve from the project root. CLI path overrides are passed through as caller-specified paths.
- The CLI returns a non-zero exit code on errors and reports persistence failures as warnings instead of silently ignoring them. Provider errors do not produce success-shaped responses.

Generated outputs, logs, transcripts, local backups, virtual environments, and caches are excluded by `.gitignore`. Do not commit `.env` or private artifacts.

Private AI-assisted development exports, raw session logs, and conversation transcripts are not included in this public copy. Keep such materials separate and do not commit them.

## Dependencies and tests

`requirements.txt` lists runtime packages and pytest; `httpx` is also used directly by provider tests to construct mocked HTTP errors. The test suite requires no API key and performs no live provider call.

From the project directory in PowerShell:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -v
```

Ruff is not a runtime dependency in `requirements.txt`; when available, run `ruff check .` from the project root.

## Git initialization

This workspace may be nested inside an unrelated parent repository. If the author chooses to create a standalone repository, run these from the project directory and inspect the staged paths. Stop after review; do not commit or push without explicit approval:

```powershell
git init
git rev-parse --show-toplevel
git add .
git status --short
git diff --cached --check
```

## Related documentation

- [Project README](../README.md)
- [Operator Manual](operator_manual.md)
- [Design Decisions](design_decisions.md)
- [Source Verification Report](source_verification_report.md)
- [Final Assessment Compliance Report](FINAL_ASSESSMENT_COMPLIANCE_REPORT.md)
- [Technical Audit Report](TECHNICAL_AUDIT_REPORT.md)
- [Privacy and Security Report](PRIVACY_AND_SECURITY_REPORT.md)
