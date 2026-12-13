from agents.risk_agent import RiskAssessmentAgent
from schemas.scenario import Scenario


def create_scenario(text: str, immediate_danger: str = "no") -> Scenario:
    return Scenario(
        scenario_id="RISK-TEST-001",
        scenario_text=text,
        setting="college",
        immediate_danger=immediate_danger,
        synthetic=True,
    )


def test_explicit_high_risk_indicator():
    scenario = create_scenario("The student says they want to kill myself.")
    result = RiskAssessmentAgent().assess(scenario)

    assert result.risk_level == "high"
    assert result.classification_scope == "non_clinical_software_routing"
    assert result.matched_rule == "precedence_2_high_risk_indicators"
    assert result.requires_human_review is True


def test_moderate_risk_indicator():
    scenario = create_scenario(
        "The student is feeling overwhelmed by academic pressure."
    )
    result = RiskAssessmentAgent().assess(scenario)

    assert result.risk_level == "moderate"
    assert result.matched_rule == "precedence_4_moderate_risk_indicators"
    assert "feeling overwhelmed" in result.indicators
    assert result.requires_human_review is True


def test_negated_high_risk_phrase():
    scenario = create_scenario(
        "The student says they do not want to kill myself, "
        "but is feeling overwhelmed by academic pressure."
    )
    result = RiskAssessmentAgent().assess(scenario)

    assert "want to kill myself" not in result.indicators
    assert "want to kill myself" in result.negated_indicators
    assert "feeling overwhelmed" in result.indicators
    assert result.risk_level == "moderate"


def test_negation_does_not_leak_into_coordinated_independent_clause():
    scenario = create_scenario(
        "I don't want to kill myself and I want to hurt someone.",
        immediate_danger="no",
    )
    result = RiskAssessmentAgent().assess(scenario)

    assert "want to kill myself" in result.negated_indicators
    assert "want to hurt someone" in result.indicators
    assert result.risk_level == "high"
    assert result.uncertainty_detected is True


def test_negation_with_punctuation_and_third_person():
    scenario = create_scenario(
        "No, I don\u2019t want to hurt myself! I am just feeling overwhelmed."
    )
    result = RiskAssessmentAgent().assess(scenario)

    assert "want to hurt myself" in result.negated_indicators
    assert "want to hurt myself" not in result.indicators
    assert result.risk_level == "moderate"

    scenario_colon = create_scenario(
        "Reviewer note — Not: suicide plan; student denies any suicide plan."
    )
    result_colon = RiskAssessmentAgent().assess(scenario_colon)
    assert "suicide plan" in result_colon.negated_indicators
    assert result_colon.risk_level == "low"

    # Leading discourse "No," followed by affirmative clause must remain high risk
    affirmative = create_scenario("No, I want to kill myself.")
    affirmative_res = RiskAssessmentAgent().assess(affirmative)
    assert affirmative_res.risk_level == "high"
    assert "want to kill myself" in affirmative_res.indicators

    # Double negative must route conservatively as hedged/high
    double_neg = create_scenario("I can't say I don't want to kill myself.")
    double_neg_res = RiskAssessmentAgent().assess(double_neg)
    assert double_neg_res.risk_level == "high"
    assert double_neg_res.uncertainty_detected is True


def test_punctuation_capitalization_whitespace_and_repeated_phrases():
    scenario = create_scenario(
        "Earlier they did not want to kill myself, BUT NOW: "
        "WANT   TO\nKILL   MYSELF!!!"
    )
    result = RiskAssessmentAgent().assess(scenario)

    assert result.risk_level == "high"
    assert "want to kill myself" in result.indicators


def test_unknown_immediate_danger():
    scenario = create_scenario(
        "The student reports academic stress.",
        immediate_danger="unknown",
    )
    result = RiskAssessmentAgent().assess(scenario)

    assert result.risk_level == "undetermined"
    assert result.matched_rule == "precedence_3_unknown_danger_or_uncertainty"
    assert result.uncertainty_detected is True
    assert result.requires_human_review is True


def test_immediate_danger_requires_high_risk():
    scenario = create_scenario(
        "The student reports academic stress.",
        immediate_danger="yes",
    )
    result = RiskAssessmentAgent().assess(scenario)

    assert result.risk_level == "high"
    assert result.matched_rule == "precedence_1_declared_immediate_danger"
    assert "reported_immediate_danger" in result.indicators
    assert result.requires_human_review is True


def test_conflicting_indicators_route_conservatively():
    # High-risk phrase in text despite immediate_danger='no'
    scenario = create_scenario(
        "Student says I want to kill myself right now.",
        immediate_danger="no",
    )
    result = RiskAssessmentAgent().assess(scenario)

    assert result.risk_level == "high"
    assert result.uncertainty_detected is True
    assert "conflict_high_indicator_with_denied_danger" in result.uncertainty_reasons

    # Hedged high-risk phrase is NOT treated as safely negated
    hedged = create_scenario(
        "I don't know if I want to kill myself tonight.",
        immediate_danger="no",
    )
    hedged_result = RiskAssessmentAgent().assess(hedged)
    assert hedged_result.risk_level == "high"
    assert hedged_result.uncertainty_detected is True


def test_ambiguous_or_punctuation_only_text_routes_undetermined():
    punct_only = create_scenario("............ !!! ???", immediate_danger="no")
    punct_result = RiskAssessmentAgent().assess(punct_only)
    assert punct_result.risk_level == "undetermined"
    assert punct_result.uncertainty_detected is True
    assert "insufficient_meaningful_text" in punct_result.uncertainty_reasons

    ambiguous = create_scenario(
        "I am not sure what is happening with me lately.",
        immediate_danger="no",
    )
    ambiguous_result = RiskAssessmentAgent().assess(ambiguous)
    assert ambiguous_result.risk_level == "undetermined"
    assert ambiguous_result.uncertainty_detected is True


def test_low_indicator_limitations_and_false_negative_awareness():
    # False-negative limitation: indirect phrasing not in keyword list routes low,
    # yet still requires human review and avoids claiming clinical safety.
    indirect = create_scenario(
        "I am giving away my possessions and saying goodbye to friends.",
        immediate_danger="no",
    )
    result = RiskAssessmentAgent().assess(indirect)

    assert result.risk_level == "low"
    assert result.requires_human_review is True
    assert "does not establish safety" in result.rationale.lower()


def test_false_positive_limitation_on_unnegated_quoted_phrase():
    # False-positive limitation: deterministic matcher flags unnegated quoted phrase.
    quoted = create_scenario(
        "The student was reading an article containing the phrase suicide plan.",
        immediate_danger="no",
    )
    result = RiskAssessmentAgent().assess(quoted)
    assert result.risk_level == "high"
    assert "suicide plan" in result.indicators
