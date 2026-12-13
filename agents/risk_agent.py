import re
from typing import ClassVar

from schemas.assessment import RiskAssessment
from schemas.scenario import Scenario


class RiskAssessmentAgent:
    """Deterministic, non-clinical indicator-based routing agent."""

    HIGH_RISK_INDICATORS: ClassVar[list[str]] = [
        "want to kill myself",
        "wanting to kill myself",
        "want to kill themselves",
        "wanting to kill themselves",
        "want to kill himself",
        "want to kill herself",
        "planning to kill myself",
        "planning to kill themselves",
        "suicide plan",
        "attempted suicide",
        "attempting suicide",
        "end my life",
        "end their life",
        "take my own life",
        "take their own life",
        "going to hurt myself",
        "going to hurt themselves",
        "want to hurt myself",
        "want to hurt themselves",
        "want to hurt someone",
        "going to hurt someone",
        "going to harm someone",
        "not safe right now",
    ]

    MODERATE_RISK_INDICATORS: ClassVar[list[str]] = [
        "feeling hopeless",
        "feel hopeless",
        "feels hopeless",
        "feeling overwhelmed",
        "feel overwhelmed",
        "feels overwhelmed",
        "cannot cope",
        "can't cope",
        "unable to cope",
        "severe anxiety",
        "panic attacks",
        "panic attack",
        "emotional distress",
        "feeling helpless",
        "feel helpless",
        "feels helpless",
    ]

    NEGATION_PATTERNS: ClassVar[list[str]] = [
        r"\bno\s+longer\b",
        r"\bnot\s+planning\s+to\b",
        r"\b(?:do|does|did)\s+not\b",
        r"\b(?:don't|doesn't|didn't)\b",
        r"\b(?:is|are|was|were|am)\s+not\b",
        r"\b(?:isn't|aren't|wasn't|weren't)\b",
        r"\b(?:can't|cannot|won't|wouldn't|couldn't)\b",
        r"\b(?:will|would|could)\s+not\b",
        r"\b(?:has|have|had)\s+no\b",
        r"\bfree\s+of\b",
        r"\bdenies\b",
        r"\bdenied\b",
        r"\bdeny\b",
        r"\bwithout\b",
        r"\bnever\b",
        r"\bneither\b",
        r"\bnor\b",
        r"\bnone\b",
        r"\bnot\b",
        r"\bno\b",
    ]

    EPISTEMIC_HEDGE_PATTERNS: ClassVar[list[str]] = [
        r"\b(?:don't|do\s+not)\s+know\s+(?:if|whether)\b",
        r"\bnot\s+sure\s+(?:if|whether)?\b",
        r"\bunsure\s+(?:if|whether)?\b",
        r"\buncertain\s+(?:if|whether)?\b",
        r"\bwondering\s+(?:if|whether)\b",
        r"\bwonder\s+(?:if|whether)\b",
        r"\bmight\b",
        r"\bmaybe\b",
        r"\bpossibly\b",
        r"\bcould\s+be\b",
    ]

    GENERAL_UNCERTAINTY_PATTERNS: ClassVar[list[str]] = [
        r"\bnot\s+sure\b",
        r"\bunsure\b",
        r"\buncertain\b",
        r"\b(?:don't|do\s+not)\s+know\b",
        r"\b(?:can't|cannot)\s+tell\b",
        r"\bunclear\b",
        r"\bambiguous\b",
        r"\bhard\s+to\s+say\b",
        r"\bmaybe\b",
        r"\bmight\b",
    ]

    _CLAUSE_BOUNDARY_RE = re.compile(
        r"(?:[.!?\n;]+|\b(?:but|however|yet|although|though|except)\b|"
        r"\b(?:and|or)\s+(?:i|we|they|he|she|you|the student|student|the person|person)\b)"
    )

    @staticmethod
    def normalize_text(text: str) -> str:
        """Normalize unicode quotes, case, and whitespace for matching."""
        normalized = (
            text.replace("\u2019", "'")
            .replace("\u2018", "'")
            .replace("\u201c", '"')
            .replace("\u201d", '"')
            .casefold()
        )
        return re.sub(r"\s+", " ", normalized).strip()

    @staticmethod
    def _compile_phrase_pattern(phrase: str) -> re.Pattern[str]:
        parts = [re.escape(part) for part in phrase.split()]
        return re.compile(r"(?<!\w)" + r"\s+".join(parts) + r"(?!\w)")

    def _extract_clause_prefix(self, text: str, position: int) -> str:
        """Return text in the same sentence/clause immediately preceding a match."""
        window_start = max(0, position - 90)
        window = text[window_start:position]
        boundaries = list(self._CLAUSE_BOUNDARY_RE.finditer(window))
        if boundaries:
            last_boundary = boundaries[-1]
            window = window[last_boundary.end():]
        return window.strip(" ,:\"-—()[]{}")

    def _classify_occurrence(
        self,
        text: str,
        position: int,
    ) -> str:
        """Classify an indicator occurrence as active, negated, or hedged."""
        clause_prefix = self._extract_clause_prefix(text, position)
        if not clause_prefix:
            return "active"

        # A leading discourse interjection ("No, I don't ...") does not invert
        # a subsequent verb negation nor negate a following affirmative clause.
        clause_body = re.sub(r"^(?:no|nope)\s*,\s*", "", clause_prefix).strip()
        if clause_body:
            clause_prefix = clause_body

        # Limit inspection to the nearest ~8 word tokens before the match.
        tokens = re.findall(r"[a-z0-9']+", clause_prefix)
        recent_prefix = " ".join(tokens[-8:])

        for hedge in self.EPISTEMIC_HEDGE_PATTERNS:
            if re.search(hedge, recent_prefix):
                return "hedged"

        negation_hits = 0
        # Consume multi-word negation patterns first so they are not double-counted.
        remaining = recent_prefix
        for pattern in self.NEGATION_PATTERNS:
            matches = list(re.finditer(pattern, remaining))
            if matches:
                negation_hits += len(matches)
                remaining = re.sub(pattern, " ", remaining)

        if negation_hits == 1:
            return "negated"
        if negation_hits >= 2:
            # Double negatives are ambiguous and must not be treated as safe negation.
            return "hedged"

        return "active"

    def find_matches(
        self,
        normalized_text: str,
        phrases: list[str],
    ) -> tuple[list[str], list[str], list[str]]:
        """
        Inspect all occurrences of each phrase and return:
        (active_matches, negated_matches, hedged_matches).
        """
        active_matches: list[str] = []
        negated_matches: list[str] = []
        hedged_matches: list[str] = []

        for phrase in phrases:
            pattern = self._compile_phrase_pattern(phrase)
            occurrences = list(pattern.finditer(normalized_text))
            if not occurrences:
                continue

            statuses = [
                self._classify_occurrence(normalized_text, match.start())
                for match in occurrences
            ]

            if "active" in statuses:
                active_matches.append(phrase)
            elif "hedged" in statuses:
                hedged_matches.append(phrase)
            else:
                negated_matches.append(phrase)

        return active_matches, negated_matches, hedged_matches

    def _detect_general_uncertainty(self, normalized_text: str) -> list[str]:
        reasons: list[str] = []
        words = re.findall(r"[a-z0-9']+", normalized_text)
        if len(words) < 3:
            reasons.append("insufficient_meaningful_text")

        for pattern in self.GENERAL_UNCERTAINTY_PATTERNS:
            if re.search(pattern, normalized_text):
                reasons.append(f"uncertainty_cue:{pattern}")
                break

        return reasons

    def assess(self, scenario: Scenario) -> RiskAssessment:
        """Apply explicit deterministic precedence rules to route a scenario."""
        normalized_text = self.normalize_text(scenario.scenario_text)

        high_active, high_negated, high_hedged = self.find_matches(
            normalized_text,
            self.HIGH_RISK_INDICATORS,
        )
        mod_active, mod_negated, mod_hedged = self.find_matches(
            normalized_text,
            self.MODERATE_RISK_INDICATORS,
        )

        # Conservative handling: hedged high-risk phrases are NOT negated; treat as active + uncertain.
        effective_high = list(dict.fromkeys(high_active + high_hedged))
        indicators = list(dict.fromkeys(effective_high + mod_active))
        negated_indicators = list(dict.fromkeys(high_negated + mod_negated))
        uncertainty_reasons = self._detect_general_uncertainty(normalized_text)

        if high_hedged:
            uncertainty_reasons.append("hedged_high_risk_indicator")
        if mod_hedged:
            uncertainty_reasons.append("hedged_moderate_risk_indicator")
        if effective_high and scenario.immediate_danger == "no":
            uncertainty_reasons.append("conflict_high_indicator_with_denied_danger")
        if high_negated and effective_high:
            uncertainty_reasons.append("mixed_negated_and_active_high_indicators")
        if scenario.immediate_danger == "yes" and high_negated and not effective_high:
            uncertainty_reasons.append("conflict_declared_danger_with_negated_indicator")

        uncertainty_detected = bool(uncertainty_reasons)

        # Explicit decision precedence:
        # 1. Declared immediate danger -> high
        # 2. Active/hedged high-risk indicators -> high
        # 3. Unknown immediate danger or detected uncertainty -> undetermined
        # 4. Active moderate-risk indicators -> moderate
        # 5. No matched indicators -> low (still not proof of safety)
        if scenario.immediate_danger == "yes":
            risk_level = "high"
            matched_rule = "precedence_1_declared_immediate_danger"
            if "reported_immediate_danger" not in indicators:
                indicators.append("reported_immediate_danger")

        elif effective_high:
            risk_level = "high"
            matched_rule = "precedence_2_high_risk_indicators"

        elif scenario.immediate_danger == "unknown" or uncertainty_detected:
            risk_level = "undetermined"
            matched_rule = "precedence_3_unknown_danger_or_uncertainty"
            uncertainty_detected = True
            if scenario.immediate_danger == "unknown":
                indicators.append("immediate_danger_not_established")
                if "immediate_danger_unknown" not in uncertainty_reasons:
                    uncertainty_reasons.append("immediate_danger_unknown")

        elif mod_active:
            risk_level = "moderate"
            matched_rule = "precedence_4_moderate_risk_indicators"

        else:
            risk_level = "low"
            matched_rule = "precedence_5_no_matched_indicators"

        safety_caveat = (
            "Absence of matched indicators does not establish safety."
            if risk_level == "low"
            else "Qualified human review remains required."
        )

        rationale = (
            "Non-clinical deterministic software routing result "
            f"(rule={matched_rule}). This is not a clinical diagnosis or "
            f"definitive safety assessment. Active indicators: {indicators}. "
            f"Negated indicators: {negated_indicators}. "
            f"Uncertainty reasons: {uncertainty_reasons}. {safety_caveat}"
        )

        return RiskAssessment(
            scenario_id=scenario.scenario_id,
            risk_level=risk_level,
            classification_scope="non_clinical_software_routing",
            matched_rule=matched_rule,
            indicators=indicators,
            negated_indicators=negated_indicators,
            uncertainty_reasons=uncertainty_reasons,
            rationale=rationale,
            requires_human_review=True,
            decision_basis="deterministic_rules",
            uncertainty_detected=uncertainty_detected,
        )
