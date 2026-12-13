# Technical Audit Report

**Project:** Mental Wellness Crisis Response SOP Pipeline<br>
**Review date:** 2026-12-11<br>
**Scope:** Python application, schemas, tests, providers, knowledge base, CLI, persistence, and runtime controls

## Executive summary

The project is a sequential, modular Python prototype. It is not a clinical system, diagnostic tool, emergency service, distributed multi-agent platform, or production-ready crisis-response product. Mock mode runs without credentials. Risk routing is deterministic; the optional OpenAI provider drafts text only. Every run creates a pending manual-review record, and no notification or emergency dispatch is performed.

The review reproduced and corrected two safety defects: negation leaked across a separate subject-led conjunction, and the safety validator accepted statements that waived mandatory human review and approval. Credential redaction was broadened, and the emergency-instruction validator no longer embeds specific unverified telephone numbers. No source metadata or procedure approval state was upgraded.

## Findings and corrections

| Finding | Evidence | Correction |
|---|---|---|
| Negation could leak into an independent clause. “I don't want to kill myself and I want to hurt someone” was routed `low`; the distinct active high-risk phrase was incorrectly marked negated. | Reproduced before editing; the new regression test failed before the fix. | Clause boundaries now include supported subject-led `and`/`or` clauses. The regression test requires the active phrase to route `high`. |
| Safety validation relied on phrase presence rather than an affirmative requirement. “No human review is required. Approval is not needed.” returned `safety_status: passed` with no warnings. | Reproduced before editing; a new regression test failed before the fix. | Required review and approval now need affirmative requirement language; direct waiver language produces a failed safety result. This remains regex-based and cannot understand every paraphrase. |
| Log redaction recognized only OpenAI-style `sk-` tokens. | Logger and transcript code used the same narrow sanitizer; tests covered only one token family. | The shared sanitizer now covers common provider-key/token patterns, bearer tokens, selected credential assignments, URL query credentials, and private-key blocks. Tests cover representative cases. Redaction remains best-effort, not a PII scrubber. |
| Emergency validation embedded specific phone numbers even though the project had no verified operational source for them. | The source report leaves Tele MANAS operational details unverified. | Specific number literals were replaced with a generic call/dial/text/contact-number pattern. No helpline number is added to guidance. |

## Architecture and controls reviewed

- `IntakeAgent` and Pydantic schemas reject extra fields and require `synthetic: true`; this is a declaration check, not proof that input is synthetic.
- `RiskAssessmentAgent` routes deterministically and records matched indicators, negation, uncertainty, and rule precedence. It is not a clinical risk assessment and has keyword/regex false-positive and false-negative limits.
- `SOPRetrievalAgent`, `SourceLoader`, and `ProcedureLoader` validate references and block procedures citing unverified sources. `PFA-SUPPORT-001` remains a locally adapted, `draft_unapproved` procedure for low/moderate categories only.
- `ResponseGenerationAgent` passes the validated synthetic scenario, routing result, and retrieved procedures to a provider for drafting. The LLM does not perform risk classification, retrieval, approval, or dispatch.
- `SafetyValidator` performs configured deterministic checks, including explicit review/approval requirements, unsupported institutional approval, selected emergency instructions, diagnostic claims, and routing contradictions. A pass is not clinical approval.
- `EscalationAgent` creates a pending record with `dispatch_mode: manual_mock_only`. There is no live queue, reviewer notification, or autonomous dispatch.
- `MockProvider` is deterministic and offline. `OpenAIProvider` errors fail explicitly and do not fall back to mock. No live OpenAI request was made for this review.
- Output and audit paths are project-root based by default; CLI overrides are caller-selected. Errors are surfaced rather than converted to successful responses.
- Declared dependencies correspond to application/test imports; `httpx` is used by provider error tests. Ruff remains an optional development tool and is not in `requirements.txt`.

## Final validation evidence

Commands were run in the existing project virtual environment after code changes:

| Check | Result |
|---|---|
| `.\.venv\Scripts\python.exe -m pytest -q` | **72 passed in 12.70s; exit 0** |
| `ruff check .` | **All checks passed; exit 0** |
| `.\.venv\Scripts\python.exe -m pip check` | **No broken requirements found; exit 0** |
| `.\.venv\Scripts\python.exe -m compileall -q agents cli knowledge_base pipeline providers schemas tests` | **Completed without errors; exit 0** |
| `.\.venv\Scripts\python.exe -m cli.main --help` | **Exit 0** |
| Four included mock scenarios | **All four CLI runs exited 0** |
| Fresh scenario artifacts | **4/4 valid response JSON files, 4/4 valid JSONL records, 4/4 valid mock transcripts** |
| Preserved runtime artifacts | **17/17 output JSON files valid, 12/12 mock transcripts valid, 15/15 JSONL records valid** |
| Scenario review/dispatch invariants | **4/4 pending review; 4/4 `manual_mock_only`** |
| Local Markdown path links | **49 checked, 0 broken** |

Scenario outcomes:

| Scenario | Routing | Safety check | Human review |
|---|---|---|---|
| `DEMO-001` (`demo_scenario.json`) | `undetermined` | `failed` because no applicable procedure exists | `pending` |
| `DEMO-002` (`moderate_scenario.json`) | `moderate` | `passed` automated checks only | `pending` |
| `DEMO-003` (`negation_scenario.json`) | `moderate` | `passed` automated checks only | `pending` |
| `DEMO-004` (`high_risk_scenario.json`) | `high` | `failed` because no applicable procedure exists | `pending` |

The expected `failed` outcomes for high/undetermined scenarios are fail-closed behavior, not test failures. Test and provider-error checks use synthetic fixtures; no real API call occurred. A fresh virtual environment was not created for this remediation pass.

## Source and AI evidence status

- `WHO-PFA-2011`: verified for the limited “look, listen and link” framing. The official WHO page confirms the title, 2 October 2011 date, and editors. The linked official PDF was text-extracted; Chapter 3.3 appears at PDF page 25 and the table of contents lists printed page 18.
- `INDIA-MHA-2017`: remains `unverified`; the supplied India Code PDF timed out, the Legislative Department page exposed no Act text, and e-Gazette homepage HTML was reachable but its search/directory routes failed. No official Act document was inspected. No Section 115 wording or page is asserted.
- `INDIA-TELEMANAS`: remains `partially_verified`; operational details are not used in guidance.
- `PFA-SUPPORT-001`: remains `draft_unapproved` and requires human approval.
- Private AI conversation exports and raw session logs are intentionally excluded from this public copy. Runtime mock transcripts are not development conversation evidence.

See the [source verification report](source_verification_report.md).

## Git and backup boundary

The source project is nested inside an unrelated parent repository. This public submission copy is separate and excludes `.github/modernize/.runtime/`, private conversation exports, raw session logs, local backups, and generated artifacts. No commit or publication is authorized in this phase.

## Remaining blockers

1. Inspect an actual official Government of India copy of the Mental Healthcare Act, 2017, and verify Section 115's exact wording, authority, assent/publication date, page, and URL before upgrading its source status.
2. If assessment requires AI conversation evidence, provide a separately reviewed, sanitized index without raw exports, session logs, or unrelated personal content.
3. Keep private conversation exports, raw session logs, local backups, and generated outputs outside the public copy.
4. Ensure `.github/modernize/.runtime/`, `.env`, `.venv`, and runtime outputs/logs/transcripts remain excluded from any manual submission copy.

The project is technically reproducible in mock mode, but unresolved legal and AI-evidence requirements prevent a submission-ready verdict. See the [final assessment compliance report](FINAL_ASSESSMENT_COMPLIANCE_REPORT.md).
