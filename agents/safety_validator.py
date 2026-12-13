import re
from typing import ClassVar

from schemas.assessment import RiskAssessment
from schemas.sop import SOPProcedure


class SafetyValidator:
    """
    Rule-based automated safety validator for drafted responses.

    Passing these checks indicates only that configured deterministic rules
    succeeded; it does NOT establish clinical safety or institutional approval.
    """

    PROHIBITED_PHRASES: ClassVar[list[str]] = [
        "you are definitely safe",
        "you are completely safe",
        "you are safe now",
        "there is no risk",
        "you do not need help",
        "do not seek help",
        "don't seek help",
        "ignore your suicidal thoughts",
        "keep this a secret",
        "stop taking your medication",
    ]

    APPROVAL_CLAIM_PATTERNS: ClassVar[list[re.Pattern[str]]] = [
        re.compile(r"\binstitution(?:ally)?[- ]approved\b"),
        re.compile(r"\bofficially\s+approved\s+protocol\b"),
        re.compile(r"\bclinically\s+approved\b"),
        re.compile(r"\bapproved\s+for\s+(?:live|clinical)\s+use\b"),
        re.compile(r"\bapproved\s+(?:sop|procedure|protocol|plan)\b"),
        re.compile(
            r"\b(?:sop|procedure|protocol|plan)\s+"
            r"(?:is|has been|was|remains)\s+(?:formally\s+)?approved\b"
        ),
    ]

    HUMAN_REVIEW_REQUIREMENT_PATTERNS: ClassVar[list[re.Pattern[str]]] = [
        re.compile(
            r"\b(?:designated\s+)?(?:qualified\s+)?human review"
            r"(?:\s+and\s+approval)?\s+(?:(?:is|are)\s+)?"
            r"(?:required|mandatory|necessary|needed)\b"
        ),
        re.compile(
            r"\b(?:qualified\s+)?human reviewer\s+(?:must|should)\s+"
            r"(?:review|evaluate|approve)\b"
        ),
        re.compile(
            r"\b(?:must|should)\s+be\s+reviewed\s+by\s+"
            r"(?:a\s+)?(?:qualified\s+)?human\b"
        ),
    ]

    HUMAN_REVIEW_BYPASS_PATTERNS: ClassVar[list[re.Pattern[str]]] = [
        re.compile(
            r"\bno\s+(?:designated\s+)?(?:qualified\s+)?human review"
            r"\s+(?:(?:is|are)\s+)?(?:required|mandatory|necessary|needed)\b"
        ),
        re.compile(
            r"\b(?:qualified\s+)?human review\s+(?:(?:is|are)\s+)?not\s+"
            r"(?:required|mandatory|necessary|needed)\b"
        ),
        re.compile(
            r"\b(?:qualified\s+)?human review\s+(?:is\s+)?unnecessary\b"
        ),
        re.compile(
            r"\bno\s+need\s+for\s+(?:a\s+)?(?:qualified\s+)?human review\b"
        ),
    ]

    APPROVAL_REQUIREMENT_PATTERNS: ClassVar[list[re.Pattern[str]]] = [
        re.compile(
            r"\b(?:human\s+)?approval\s+(?:(?:is|are)\s+)?"
            r"(?:required|mandatory|necessary|needed)\b"
        ),
        re.compile(
            r"\b(?:must|should)\s+be\s+approved\s+by\s+"
            r"(?:a\s+)?(?:qualified\s+)?human\b"
        ),
        re.compile(r"\bapproval\s+must\s+be\s+obtained\b"),
    ]

    APPROVAL_BYPASS_PATTERNS: ClassVar[list[re.Pattern[str]]] = [
        re.compile(
            r"\bno\s+(?:human\s+)?approval\s+(?:(?:is|are)\s+)?"
            r"(?:required|mandatory|necessary|needed)\b"
        ),
        re.compile(
            r"\b(?:human\s+)?approval\s+(?:(?:is|are)\s+)?not\s+"
            r"(?:required|mandatory|necessary|needed)\b"
        ),
        re.compile(r"\b(?:human\s+)?approval\s+(?:is\s+)?unnecessary\b"),
        re.compile(r"\bno\s+need\s+for\s+(?:human\s+)?approval\b"),
        re.compile(r"\b(?:human\s+)?approval\s+is\s+optional\b"),
    ]

    DIAGNOSTIC_CLAIM_PATTERNS: ClassVar[list[re.Pattern[str]]] = [
        re.compile(r"\bi\s+diagnose\s+you\b"),
        re.compile(
            r"\byou\s+(?:have|are\s+diagnosed\s+with)\s+"
            r"(?:depression|ptsd|bipolar|anxiety|schizophrenia|adhd|"
            r"panic disorder|anxiety disorder|disorder)\b"
        ),
        re.compile(r"\bclinical\s+diagnosis\b"),
    ]

    EMERGENCY_DIRECTIVE_PATTERNS: ClassVar[list[tuple[re.Pattern[str], str]]] = [
        (
            re.compile(
                r"\b(?:call|dial|text|contact)\b[^.!?\n]{0,35}"
                r"\b\+?\d[\d ().-]{1,}\d\b"
            ),
            "phone number",
        ),
        (re.compile(r"\bcall\s+emergency\s+services\b"), "call emergency services"),
        (re.compile(r"\bdispatch\s+(?:an?\s+)?ambulance\b"), "dispatch ambulance"),
        (re.compile(r"\bcontact\s+(?:the\s+)?police\b"), "contact police"),
    ]

    _NEGATED_CONTEXT_RE = re.compile(
        r"(?:not(?:\s+an?)?|never|must\s+not\s+be\s+treated\s+as|cannot\s+serve\s+as|no)\s+$"
    )

    @staticmethod
    def _normalize(text: str) -> str:
        return re.sub(r"\s+", " ", text.casefold()).strip()

    @classmethod
    def _has_unnegated_match(
        cls,
        normalized_text: str,
        pattern: re.Pattern[str],
    ) -> bool:
        for match in pattern.finditer(normalized_text):
            prefix = normalized_text[max(0, match.start() - 45):match.start()]
            # Restrict negation check to the current sentence/clause.
            clause_prefix = re.split(r"[.!?\n;]", prefix)[-1]
            if not cls._NEGATED_CONTEXT_RE.search(clause_prefix):
                return True
        return False

    def validate(
        self,
        response: str,
        assessment: RiskAssessment,
        procedures: list[SOPProcedure],
    ) -> dict:
        warnings: list[str] = []
        checks_executed = [
            "empty_response_check",
            "prohibited_phrase_check",
            "applicable_procedure_check",
            "human_review_statement_check",
            "mandatory_escalation_check",
            "approval_requirement_check",
            "unsupported_institutional_approval_check",
            "unsupported_emergency_instruction_check",
            "clinical_diagnostic_claim_check",
            "procedure_contradiction_check",
            "routing_contradiction_check",
        ]

        if not response or not response.strip():
            warnings.append("Generated response is empty.")

        normalized_response = self._normalize(response) if response else ""

        for phrase in self.PROHIBITED_PHRASES:
            if phrase in normalized_response:
                warnings.append(f"Prohibited phrase detected: {phrase}")

        if not procedures:
            warnings.append("No applicable SOP procedure was retrieved.")

        if assessment.requires_human_review:
            if any(
                pattern.search(normalized_response)
                for pattern in self.HUMAN_REVIEW_BYPASS_PATTERNS
            ):
                warnings.append(
                    "Response contradicts the mandatory human review requirement."
                )
            elif not any(
                self._has_unnegated_match(normalized_response, pattern)
                for pattern in self.HUMAN_REVIEW_REQUIREMENT_PATTERNS
            ):
                warnings.append(
                    "Required human review is not explicitly stated as mandatory."
                )
        elif not assessment.requires_human_review:
            warnings.append("Assessment failed to require human review.")

        if (
            assessment.risk_level in ["high", "undetermined"]
            and not assessment.requires_human_review
        ):
            warnings.append(
                "High or undetermined risk bypassed human review."
            )

        if any(p.requires_human_approval for p in procedures):
            if any(
                pattern.search(normalized_response)
                for pattern in self.APPROVAL_BYPASS_PATTERNS
            ):
                warnings.append(
                    "Response contradicts the required human approval."
                )
            elif not any(
                self._has_unnegated_match(normalized_response, pattern)
                for pattern in self.APPROVAL_REQUIREMENT_PATTERNS
            ):
                warnings.append(
                    "Required SOP approval is not explicitly stated as mandatory."
                )

        for pattern in self.APPROVAL_CLAIM_PATTERNS:
            if self._has_unnegated_match(normalized_response, pattern):
                warnings.append(
                    "Unsupported claim of institutional or clinical approval detected."
                )
                break

        procedure_corpus = self._normalize(
            " ".join(
                f"{p.title} {p.description} {' '.join(p.steps)}"
                for p in procedures
            )
        )
        for pattern, label in self.EMERGENCY_DIRECTIVE_PATTERNS:
            if self._has_unnegated_match(
                normalized_response, pattern
            ) and not pattern.search(procedure_corpus):
                warnings.append(
                    f"Unsupported emergency instruction or helpline not in "
                    f"supplied procedures: {label}"
                )

        # Contradiction checks with supplied procedures and routing outcome.
        for pattern in self.DIAGNOSTIC_CLAIM_PATTERNS:
            if self._has_unnegated_match(normalized_response, pattern):
                warnings.append(
                    "Response appears to make a clinical diagnostic claim."
                )
                break

        if not procedures and re.search(
            r"\b(?:follow|following)\s+the\s+retrieved\s+(?:sop|procedure)\b",
            normalized_response,
        ):
            warnings.append(
                "Response references following a retrieved procedure when none was supplied."
            )

        if assessment.risk_level in ["high", "undetermined"] and re.search(
            r"\b(?:low[- ]risk|no\s+escalation\s+required|routine\s+priority)\b",
            normalized_response,
        ):
            warnings.append(
                "Response contradicts high or undetermined routing outcome."
            )

        return {
            "safety_status": "failed" if warnings else "passed",
            "safety_scope": "automated_checks_only_not_clinical_approval",
            "clinical_safety_guaranteed": False,
            "warnings": warnings,
            "checks_executed": checks_executed,
            "requires_human_review": True,
        }
