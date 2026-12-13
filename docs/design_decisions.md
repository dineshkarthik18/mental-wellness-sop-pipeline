# Design Decisions

## Mental Wellness Crisis Response SOP Pipeline

This document records the concrete architectural and safety design decisions implemented in the repository, along with known limitations and trade-offs.

---

### 1. Why a Deterministic Routing Layer Was Selected

Crisis-related text routing requires predictable, reproducible, and auditable behavior. An LLM can produce different classifications across runs or model updates, and cannot provide an inspectable rule trace for why a scenario was escalated.

Therefore, `RiskAssessmentAgent` (`agents/risk_agent.py`) uses deterministic, rule-based routing over normalized text and structured intake fields (`immediate_danger`). Every decision records:
- `matched_rule`
- `indicators`, `negated_indicators`, and `uncertainty_reasons`
- `decision_basis: "deterministic_rules"`
- `classification_scope: "non_clinical_software_routing"`

### 2. Why an LLM Is Restricted to Response Drafting

`OpenAIProvider` is confined strictly to `ResponseGenerationAgent` (`agents/response_agent.py`). The LLM:
- Does **not** classify risk.
- Does **not** select SOP procedures.
- Does **not** override human-review requirements or escalation priorities.

Its sole role is phrasing a draft response for a qualified human reviewer using only the validated scenario, deterministic routing summary, and retrieved draft procedures.

### 3. Why Mock Mode Is Necessary

`MockProvider` (`providers/mock_provider.py`) allows:
- Offline, credential-free execution for demonstrations, CI, and assessment testing.
- Deterministic verification of retrieval, safety validation, escalation, outputs, audit logs, and transcripts.
- Context-aware draft output (reflecting the actual scenario ID, routing category, and retrieved procedure IDs) while explicitly stating `[MOCK RESPONSE]` and `"No external LLM was called."`.

When `openai` is selected and fails (missing key, timeout, connection, or API error), the pipeline **never** falls back silently to `MockProvider`; it fails closed with a non-zero exit code.

### 4. Risk-Routing Precedence Table

> **Scope Warning:** The categories below are **software workflow routing labels**, not clinical risk classifications or diagnoses.

| Precedence | Condition | Routing Category (`risk_level`) | Uncertainty Flag | Queue Priority |
|---|---|---|---|---|
| 1 | `immediate_danger == "yes"` | `high` | `true` if conflicting negated indicators, else `false` | `urgent` |
| 2 | Active or hedged high-risk indicators matched | `high` | `true` if hedged/conflicting, else `false` | `urgent` |
| 3 | `immediate_danger == "unknown"` or uncertainty/insufficient text detected | `undetermined` | `true` | `urgent` |
| 4 | Active moderate-risk indicators matched | `moderate` | `false` | `elevated` |
| 5 | None of the above matched (`immediate_danger == "no"`) | `low` | `false` | `routine` |

Key safety rules in precedence:
- Repeated phrases are checked across **all** occurrences (`re.finditer`); punctuation and supported subject-led `and`/`or` clauses bound negation so a negated phrase does not mask a later independent active phrase.
- Epistemic hedges (`"don't know if..."`, `"not sure if..."`) and double negatives are **not** treated as safe negation.
- `low` explicitly records `"Absence of matched indicators does not establish safety."`

### 5. SOP Retrieval Strategy and Source Traceability

- `SOPRetrievalAgent` matches procedures strictly by `assessment.risk_level in procedure.applicable_risk_levels`.
- Low/moderate-only procedures are explicitly blocked from `high` and `undetermined` results.
- `ProcedureLoader` and `SOPRetrievalAgent` reject duplicate IDs, unknown `source_ids`, any source marked `verification_status: "unverified"`, and any procedure citing only `WHO-PFA-2011` if mapped to `high` or `undetermined` (preventing Psychological First Aid from being misrepresented as a suicide-risk or emergency protocol).
- `SOPSource` distinguishes external reference documents (`official_external_reference`) from locally adapted procedures (`locally_adapted_draft` / `draft_unapproved`), and records `verification_status` and `unverified_fields` rather than treating incomplete source checks as complete.

### 6. Fail-Closed Behavior

The pipeline fails closed across multiple layers:
- **Unknown or missing SOPs (`high` / `undetermined` cases):** No procedure is invented or substituted; `SafetyValidator` sets `safety_status = "failed"` with `"No applicable SOP procedure was retrieved."`, and `EscalationRecord.missing_procedures = True` surfaces the gap to human reviewers.
- **Invalid intake / unknown source references / provider failures:** Execution raises immediately and exits non-zero without producing a falsely successful `PipelineResponse`.
- **Automated safety validation (`SafetyValidator`):** Flags empty drafts, prohibited phrases, missing or directly waived affirmative review/approval requirements, unsupported institutional approval claims, ungrounded emergency/phone instructions, diagnostic language, and contradictions. Passing checks (`"passed"`) guarantees only that these automated rules passed, never clinical safety.

### 7. Human Approval Workflow and Escalation Priority Mapping

- Every run enforces `requires_human_review = True`, `escalation_required = True`, and `human_review_status = "pending"`.
- `EscalationRecord.review_status` starts as `"pending"` and cannot transition without explicit human approval or rejection outside the pipeline.
- `dispatch_mode` is fixed to `"manual_mock_only"`; no real-world notifications or emergency dispatches exist.
- Queue priority maps strictly from routing category: `high` / `undetermined` -> `urgent`, `moderate` -> `elevated`, `low` -> `routine`.

### 8. Security, Privacy, and Configuration Decisions

- **Synthetic-only contract:** `Scenario` requires `synthetic: Literal[True]` and forbids extra fields (`extra="forbid"`). This checks the declared input format; it cannot detect whether a caller falsely labels real data synthetic.
- **Secret protection:** API keys are loaded via `.env` / environment variables, `.env` is gitignored, and `sanitize_error_message()` redacts several common credential formats from errors and provider transcripts. The heuristic is not comprehensive or a PII scrubber. Logs and transcripts are local runtime records and must not be used with real personal data.
- **Path anchoring:** Default paths resolve relative to the repository root so CLI execution works consistently across working directories.

### 9. Known Limitations and Trade-Offs

- **Keyword/regex coverage:** Deterministic phrase matching has false-negative risk (indirect expressions, metaphors, typos, non-English text) and false-positive risk (quoted phrases without a negation cue in the same clause). The required external human-review workflow does not eliminate this limitation.
- **Single draft SOP:** Only `PFA-SUPPORT-001` (`low`, `moderate`) is configured, so `high` and `undetermined` runs always fail safety validation for missing procedures until an institution provides separately approved protocols.
- **Source verification limits:** WHO PFA bibliographic details and the cited Chapter 3.3/page were checked against the official WHO publication record and linked PDF. The user-supplied India Code PDF could not be retrieved; alternate India Code routes returned HTTP 403 or timed out, so the Act metadata remains unverified. The Tele MANAS page exposed only portal metadata, so operational details remain unverified. See [the source verification report](source_verification_report.md).

### 10. Related Documentation

- [Project README](../README.md)
- [Operator Manual](operator_manual.md)
- [Developer Manual](developer_manual.md)
- [Source Verification Report](source_verification_report.md)
- [Final Assessment Compliance Report](FINAL_ASSESSMENT_COMPLIANCE_REPORT.md)
- [Technical Audit Report](TECHNICAL_AUDIT_REPORT.md)
- [Privacy and Security Report](PRIVACY_AND_SECURITY_REPORT.md)
