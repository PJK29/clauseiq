"""Deterministic confidence scoring from the documented heuristic."""

from ..schemas import ConfidenceAssessment, ConfidenceBand, ConfidenceComponents


def calculate_confidence(
    *,
    detection_agreement: float,
    evidence_agreement: float,
    rule_validation: float,
    missing_evidence: bool = False,
    agent_disagreement: bool = False,
    critical_deviation: bool = False,
    unsupported_redline: bool = False,
) -> ConfidenceAssessment:
    """Score consensus as 0.4D + 0.3E + 0.3R, with review overrides."""
    components = ConfidenceComponents(
        detection_agreement=detection_agreement,
        evidence_agreement=evidence_agreement,
        rule_validation=rule_validation,
    )
    score = round(
        0.4 * components.detection_agreement
        + 0.3 * components.evidence_agreement
        + 0.3 * components.rule_validation,
        2,
    )

    if score >= 85:
        band = ConfidenceBand.HIGH
    elif score >= 65:
        band = ConfidenceBand.REVIEW_REQUIRED
    else:
        band = ConfidenceBand.MANUAL_ESCALATION

    reasons: list[str] = []
    if missing_evidence:
        reasons.append("Supporting clause evidence is missing.")
    if agent_disagreement:
        reasons.append("Agent assessments disagree.")
    if critical_deviation:
        reasons.append("Critical deviations always require human review.")
    if unsupported_redline:
        reasons.append("The proposed redline failed evidence validation and must not be used.")

    # Every result remains subject to human approval, including high-confidence suggestions.
    return ConfidenceAssessment(
        score=score,
        band=band,
        components=components,
        human_review_required=True,
        reasons=reasons,
    )
