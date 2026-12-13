# Privacy and Security Report

**Project:** Mental Wellness Crisis Response SOP Pipeline<br>
**Review date:** 2026-12-11<br>
**Scope:** Public project copy, generated/runtime exclusions, AI evidence exclusion, configuration, and GitHub preparation

## Executive summary

No live provider request was made. Runtime scenarios are required to declare `synthetic: true`, but that flag cannot prove the content is synthetic. The system persists scenario-derived text in output and transcript files and, in optional OpenAI mode, sends scenario-derived prompts to the configured external provider. Therefore, real personal, health, or confidential data must not be entered.

The logger/transcript sanitizer now redacts several common credential formats, but it does not detect or remove personal information and cannot guarantee that every secret format is caught. Private AI conversation exports, raw session logs, and local backup archives are excluded from this public copy; no evidence hashes or local backup details are included.

## Scan results

The final pattern scan covered all 53 staged files (53 text files). Match values were not printed. All credential-shaped test matches are synthetic redaction fixtures. Two generic assignment matches in `providers/openai_provider.py` are environment-variable/client configuration code, not embedded credentials. Pattern scans are not proof that no personal information exists.

| Pattern | Result | Interpretation |
|---|---:|---|
| OpenAI-style key shape | 13 matches in test fixtures | Synthetic redaction-test strings; no live provider call was made. |
| GitHub token shape | 2 matches in test fixtures | Synthetic redaction-test strings. |
| AWS access-key shape | 2 matches in test fixtures | Synthetic redaction-test strings. |
| Bearer-token shape | 2 matches in test fixtures | Synthetic redaction-test strings. |
| Generic credential assignment | 2 matches in test fixtures; 2 in provider configuration code | Test values are synthetic; provider matches refer to environment/client wiring and contain no embedded credential. |
| Private-key block | 0 | No private-key block detected. |
| Email address | 0 | No email-shaped values detected by the scan. |
| Indian mobile-number shape | 0 | No matching mobile-number-shaped values detected. |
| Absolute user path or private export/archive identifier | 0 | No local profile paths, raw session-export IDs, or backup identifiers were found in staged text. |

## Storage, transmission, and controls

- `.env` was absent; `.env.example` contains an empty API-key setting and non-secret defaults. `.gitignore` excludes `.env` variants except `.env.example`, secret/key files, credentials directories, virtual environments, caches, outputs, logs, transcripts, backups, and the local `.github/modernize/.runtime/` directory.
- `RunLogger` persists execution metadata and sanitized failure text in JSONL. It omits unvalidated scenario IDs on failure.
- `TranscriptLogger` persists provider prompts and responses. Those prompts contain scenario text; best-effort credential redaction does not remove PII.
- `OutputWriter` stores structured response content. Runtime outputs/logs/transcripts are ignored by Git and must be excluded from a manual submission archive unless a specific safe sample is intentionally selected.
- Mock runs are deterministic and offline. Optional OpenAI mode sends synthetic prompt content to the configured service; no request was made during this audit.
- Tests use credential-shaped synthetic strings only to verify redaction. Tests monkeypatch network calls; no real credentials or provider requests were used.
- Existing project records were parsed successfully: 17 output JSON files, 15 JSONL records, and 12 mock transcripts. All transcript files were marked as mock-provider records. Fresh scenario artifacts were also checked: 4/4 output JSON files, 4/4 JSONL records, and 4/4 mock transcripts validated.

## AI evidence privacy

Private AI conversation exports, raw session logs, the source evidence note, and the evidence archive are intentionally excluded from this public copy. No sanitized AI evidence index is included. Application mock runtime transcripts must not be presented as development conversations. If assessment requires conversation provenance, provide a separately reviewed, sanitized index without raw conversation content.

## GitHub and manual archive handling

- The directory `.github/modernize/.runtime/` contains generated local extension state and is excluded from this public copy.
- The source project is nested under an unrelated parent repository. This separate copy is prepared without modifying the source or parent; no commit or publication is authorized in this phase.
- The public copy includes source modules, tests, synthetic scenarios, knowledge-base metadata, requirements, `.env.example`, and reviewed documentation.
- Exclude `.env`, `.venv`, caches, `.github/modernize/.runtime/`, runtime outputs/logs/transcripts, local backups, raw AI conversation exports, the interaction log directory, the evidence note, and the evidence archive. Inspect the final file list before publication.

## Residual limitations and actions

1. Do not use this prototype with real personal, health, or confidential data. The `synthetic` flag and credential sanitizer are not privacy controls sufficient for production.
2. Keep all private conversation exports, raw session logs, and local evidence archives out of the public copy.
3. If an assessment requires AI evidence, prepare and review a sanitized index separately; do not publish raw conversation content.
4. Do not publish or push the project until a standalone repository copy has been reviewed and the legal-source and AI-evidence blockers are resolved.

See the [technical audit report](TECHNICAL_AUDIT_REPORT.md), [source verification report](source_verification_report.md), and [final compliance report](FINAL_ASSESSMENT_COMPLIANCE_REPORT.md).
